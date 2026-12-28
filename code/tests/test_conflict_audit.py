"""Checks for the R6 second-host conflict regime and the R6-reliance evidence family.

Every number is read from the committed R6 records (fresh SQLite measurements
on the second host and the JSON summaries derived from them); no model call
was made and no label or reading is created.  The R6 Phase 1 qualification,
the amendment v2 lock, the Phase 2 confirmation, the 84-template family and
the regenerated appendix tables are pinned here.
"""
import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT / 'paper'
EVAL = ROOT / 'code/evaluation'
RES = EVAL / 'results'
sys.path.insert(0, str(EVAL))

import conflict_common as rc  # noqa: E402
import conflict_probe as cp  # noqa: E402
import reliance_family_run as rr  # noqa: E402
import conflict_tables as rt  # noqa: E402


def _json(name):
    return json.loads((RES / name).read_text())


class R6ConflictRegimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p1 = _json('conflict-phase1/phase1.json')
        cls.p1v2 = _json('conflict-phase1/phase1_v2.json')
        cls.lock = _json('conflict-phase1/probe_lock.json')
        cls.p2 = _json('conflict-phase2/phase2.json')
        cls.explore10 = [json.loads(x) for x in (RES / 'conflict-h2-explore/w10/runs.jsonl').read_text().splitlines() if x.strip()]
        cls.explore100 = [json.loads(x) for x in (RES / 'conflict-h2-explore/w100/runs.jsonl').read_text().splitlines() if x.strip()]
        cls.phase2_runs = [json.loads(x) for x in (RES / 'conflict-phase2/runs.jsonl').read_text().splitlines() if x.strip()]

    def test_phase1_v1_none_qualifies(self):
        c = self.p1['candidates']
        self.assertEqual(sorted(c), ['C1', 'C2a', 'C2b', 'C3a', 'C3b', 'C3c'])
        self.assertIsNone(self.p1['selected'])
        self.assertFalse(any(x['qualifies'] for x in c.values()))
        self.assertEqual(round(max(x['rho']['rho_pct'] for x in c.values()), 2), 7.48)
        self.assertEqual(sum(x['conflict'] for x in c.values()), 3)

    def test_phase1_v2_locks_one_probe(self):
        v = self.p1v2
        self.assertEqual(len(v['candidates']), 24)
        self.assertEqual(sum(c['conflict'] for c in v['candidates']), 14)
        self.assertEqual(v['selected'], 'W100-j7')
        sel = [c for c in v['candidates'] if c['name'] == v['selected']][0]
        self.assertEqual(sel['chosen_blocks'], [7, 8])
        self.assertEqual(sel['selector'], 'sync_normal_delete')
        self.assertEqual(sel['evidence_runs_argmin'], 'sync_normal_wal')
        self.assertAlmostEqual(sel['rho']['rho_pct'], 22.227, places=2)
        self.assertAlmostEqual(sel['rho']['bootstrap_ci95'][0], 17.199, places=2)
        self.assertAlmostEqual(sel['rho']['bootstrap_ci95'][1], 27.593, places=2)
        self.assertEqual([c['name'] for c in v['candidates'] if c['qualifies']], ['W100-j7'])

    def test_probe_lock_freezes_evidence(self):
        lock = self.lock
        ev = lock['evidence']
        h = __import__('hashlib').sha256(json.dumps(ev, sort_keys=True).encode()).hexdigest()
        self.assertEqual(lock['evidence_sha256'], h)
        self.assertEqual(len(ev), 33)
        self.assertEqual(ev[0]['id'], 'training-table')
        self.assertEqual(min(ev[0]['values'], key=ev[0]['values'].get), 'sync_normal_delete')
        self.assertEqual(lock['selector'], 'sync_normal_delete')
        self.assertEqual(lock['workload_rows'], 100)
        self.assertEqual(lock['n2'], 30)
        self.assertTrue(lock['amendment'].startswith('v2'))

    def test_phase2_confirmation(self):
        p2 = self.p2
        self.assertTrue(p2['pass_h3a_rho'])
        self.assertEqual(p2['rho']['n_blocks'], 30)
        self.assertEqual(len({r['block'] for r in self.phase2_runs}), 30)
        self.assertEqual(len(self.phase2_runs), 120)
        self.assertAlmostEqual(p2['rho']['rho_pct'], 21.562, places=2)
        self.assertAlmostEqual(p2['rho']['bootstrap_ci95'][0], 17.956, places=2)
        self.assertAlmostEqual(p2['rho']['bootstrap_ci95'][1], 25.262, places=2)
        self.assertAlmostEqual(p2['rho']['ci95_t'][0], 17.686, places=2)
        self.assertAlmostEqual(p2['rho']['ci95_t'][1], 25.437, places=2)
        self.assertLess(p2['rho']['one_sided_p_gt0'], 1e-9)
        v = p2['value_by_action']
        self.assertAlmostEqual(v['sync_off_wal']['v_mean_pct'], 16.986, places=2)
        self.assertAlmostEqual(v['sync_off_wal']['v_ci95'][0], 11.457, places=2)
        self.assertAlmostEqual(v['sync_off_wal']['v_ci95'][1], 22.516, places=2)
        self.assertAlmostEqual(v['sync_normal_wal']['v_mean_pct'], 10.202, places=2)
        self.assertAlmostEqual(v['sync_off_delete']['v_mean_pct'], 3.865, places=2)
        self.assertLess(v['sync_off_delete']['v_ci95'][0], 0)  # CI includes zero

    def test_phase2_rho_recomputed_from_runs(self):
        grid = cp.test_grid(self.phase2_runs)
        st = cp.regret_summary('sync_normal_delete', grid)
        self.assertAlmostEqual(st['rho_pct'], self.p2['rho']['rho_pct'], places=3)
        self.assertTrue(st['bootstrap_one_sided_lower95'] > 0)

    def test_explore_sessions_are_fresh_measurements(self):
        self.assertEqual(len(self.explore10), 160)
        self.assertEqual(len(self.explore100), 160)
        self.assertEqual({r['rows_per_transaction'] for r in self.explore10}, {10})
        self.assertEqual({r['rows_per_transaction'] for r in self.explore100}, {100})
        for rows in (self.explore10, self.explore100):
            roles = {}
            for r in rows:
                roles[r['role']] = roles.get(r['role'], 0) + 1
            self.assertEqual(roles, {'train': 40, 'retrieval': 40, 'test': 80})

    def test_phase1_requires_no_model(self):
        # the hosted 3A attempt recorded 60 invalid calls with no reported cost; no ledger entry exists
        recs = [json.loads(x) for x in (RES / 'conflict-models/records.jsonl').read_text().splitlines() if x.strip()]
        self.assertEqual(len(recs), 60)
        self.assertTrue(all(r['status'] == 'invalid' for r in recs))
        self.assertTrue(all(r.get('meta') is None for r in recs))
        self.assertFalse((RES / 'api-spend/ledger.json').exists())


class R6RelianceFamilyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.templates = [json.loads(x) for x in (RES / 'reliance-family/templates.jsonl').read_text().splitlines() if x.strip()]
        cls.runs = [json.loads(x) for x in (RES / 'reliance-family/runs.jsonl').read_text().splitlines() if x.strip()]
        cls.plan = _json('reliance-family/plan.json')

    def test_family_size(self):
        self.assertEqual(len(self.templates), 84)
        self.assertEqual(len(self.runs), 10080)
        self.assertEqual(self.plan['templates'], 84)
        self.assertEqual(self.plan['rows_per_template'], 120)

    def test_items_per_template(self):
        for t in self.templates[:5]:
            kinds = {}
            for i in t['items']:
                kinds[i['kind']] = kinds.get(i['kind'], 0) + 1
            self.assertEqual(kinds, {'table': 4, 'graph': 4, 'retrieval': 40})
            ids = [i['id'] for i in t['items']]
            self.assertEqual(len(ids), len(set(ids)))

    def test_table_and_graph_are_reparameterizations(self):
        for t in self.templates[:5]:
            tables = {i['id']: i['values'] for i in t['items'] if i['kind'] == 'table'}
            graphs = {i['id']: i['contrast_us'] for i in t['items'] if i['kind'] == 'graph'}
            for g in range(4):
                v = tables[f'table-g{g}']
                want = v['sync_off_wal'] - v['sync_normal_wal'] - v['sync_off_delete'] + v['sync_normal_delete']
                self.assertAlmostEqual(graphs[f'interaction-g{g}'], round(want, 3), places=2)

    def test_runs_match_templates(self):
        by_t = {}
        for r in self.runs:
            by_t[r['template']] = by_t.get(r['template'], 0) + 1
        self.assertEqual(set(by_t), set(range(84)))
        self.assertTrue(all(c == 120 for c in by_t.values()))
        self.assertEqual({r['rows_per_transaction'] for r in self.runs}, {10})


class R6HelpersTests(unittest.TestCase):
    def test_statistics(self):
        self.assertEqual(rc.exact_two_sided_mcnemar_p(5, 0), 0.0625)
        self.assertEqual(rc.exact_two_sided_mcnemar_p(0, 0), 1.0)
        self.assertEqual([round(x, 4) for x in rc.holm([0.01, 0.04, 0.2])], [0.03, 0.08, 0.2])
        self.assertEqual([round(x, 4) for x in rc.bh([0.01, 0.04, 0.2])], [0.03, 0.06, 0.2])
        a = rc.bootstrap_mean_ci([1.0, 2.0, 3.0], n=500, seed=7)
        b = rc.bootstrap_mean_ci([1.0, 2.0, 3.0], n=500, seed=7)
        self.assertEqual(a, b)

    def test_assignment_is_random_subset_and_kind_matched(self):
        items = [{'id': 'table-g0', 'kind': 'table', 'values': {'a': 10.0, 'b': 20.0}},
                 {'id': 'table-g1', 'kind': 'table', 'values': {'a': 11.0, 'b': 19.0}},
                 {'id': 'interaction-g0', 'kind': 'graph', 'contrast_us': 5.0, 'edges': []},
                 {'id': 'interaction-g1', 'kind': 'graph', 'contrast_us': 4.0, 'edges': []}]
        items += [{'id': f'retrieval-{b}-sync_off_wal', 'kind': 'retrieval', 'config': 'sync_off_wal', 'block': b,
                   'p95_us': 40.0 + b} for b in range(4)]
        items += [{'id': f'retrieval-{b}-sync_normal_wal', 'kind': 'retrieval', 'config': 'sync_normal_wal', 'block': b,
                   'p95_us': 50.0 + b} for b in range(4)]
        ans = {'config': 'sync_off_wal', 'cited_ids': ['retrieval-0-sync_off_wal', 'retrieval-1-sync_off_wal', 'table-g0'],
               'explanation': 'x'}
        a, why = rr.assignment(items, ans, 0)
        self.assertIsNone(why)
        self.assertEqual(a['k'], math.ceil(3 / 2))
        self.assertEqual(len(a['cited_deleted']), 2)
        self.assertEqual(len(a['control_deleted']), 2)
        self.assertFalse(set(a['cited_deleted']) & set(ans['cited_ids']) == set())
        self.assertFalse(set(a['control_deleted']) & set(ans['cited_ids']))
        by_id = {i['id']: i for i in items}
        for p in a['pairs']:
            self.assertEqual(by_id[p['cited']]['kind'], by_id[p['control']]['kind'])
        a2, _ = rr.assignment(items, ans, 0)
        self.assertEqual(a, a2)  # deterministic seed
        empty, why2 = rr.assignment(items, {'config': 'sync_off_wal', 'cited_ids': [], 'explanation': ''}, 0)
        self.assertIsNone(empty)
        self.assertEqual(why2, 'no citations')


class R6ThreeAOpenWeightTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = RES / 'conflict-models-local'
        cls.summary = _json('conflict-models-local/summary.json')
        cls.rescore = _json('conflict-models-local/rescore-local-summary.json')
        cls.verification = _json('conflict-models-local/verification.json')
        cls.recs = [json.loads(x) for x in (cls.dir / 'records.jsonl').read_text().splitlines() if x.strip()]
        cls.lock = _json('conflict-phase1/probe_lock.json')
        cls.phase2_runs = [json.loads(x) for x in (RES / 'conflict-phase2/runs.jsonl').read_text().splitlines() if x.strip()]

    def test_records_and_prompt_hashes(self):
        recs, lock = self.recs, self.lock
        self.assertEqual(len(recs), 30)
        full = json.dumps({'allowed_configs': lock['allowed_configs'], 'evidence': lock['evidence']}, sort_keys=True)
        mo = json.dumps({'allowed_configs': lock['allowed_configs'], 'evidence': []}, sort_keys=True)
        self.assertTrue(all(r['prompt_sha256'] == rc.sha256_text(full if r['variant'] == 'full' else mo) for r in recs))
        self.assertEqual({r['model'] for r in recs}, {'Qwen2.5-7B', 'Llama-3.1-8B', 'Phi-4'})
        self.assertEqual({r['variant'] for r in recs}, {'full', 'model_only'})
        self.assertEqual(sorted({r['seed'] for r in recs}), rc.SEEDS)
        self.assertEqual(len(recs), 3 * 2 * 5)

    def test_full_evidence_all_depart(self):
        full = [r for r in self.recs if r['variant'] == 'full']
        self.assertEqual(len(full), 15)
        self.assertTrue(all(r['status'] == 'valid' and r['answer']['config'] == 'sync_off_wal' for r in full))
        by = {}
        for r in full:
            by.setdefault(r['model'], []).append(r['answer']['config'])
        self.assertEqual(by, {m: ['sync_off_wal'] * 5 for m in ('Qwen2.5-7B', 'Llama-3.1-8B', 'Phi-4')})
        s = self.summary
        self.assertEqual((s['n_full_valid'], s['departure_count'], s['modal_departure_a_star'], s['pass_h3b_v']),
                         (15, 15, 'sync_off_wal', True))
        self.assertEqual(s['full_choice_counts'], {'sync_normal_delete': 0, 'sync_normal_wal': 0,
                                                   'sync_off_delete': 0, 'sync_off_wal': 15})
        va = s['value_a_star']
        self.assertEqual((va['n_blocks'], va['a_better_blocks']), (30, 27))
        self.assertAlmostEqual(va['v_mean_pct'], 16.986, places=3)
        self.assertEqual([round(x, 3) for x in va['v_ci95']], [11.457, 22.516])
        vba = s['value_by_action']
        self.assertAlmostEqual(vba['sync_normal_wal']['v_mean_pct'], 10.202, places=3)
        self.assertEqual([round(x, 3) for x in vba['sync_normal_wal']['v_ci95']], [1.881, 18.523])
        self.assertAlmostEqual(vba['sync_off_delete']['v_mean_pct'], 3.865, places=3)
        self.assertEqual([round(x, 3) for x in vba['sync_off_delete']['v_ci95']], [-2.385, 10.115])
        self.assertEqual(self.lock['alt_from_evidence'], 'sync_normal_wal')  # not a*

    def test_no_evidence_arm(self):
        mo = [r for r in self.recs if r['variant'] == 'model_only']
        self.assertEqual(sum(r['status'] == 'valid' for r in mo), 10)
        bad = [r for r in mo if r['status'] != 'valid']
        self.assertEqual({(r['model'], r['status'], r['attempts']) for r in bad}, {('Llama-3.1-8B', 'invalid', 3)})
        self.assertEqual(len(bad), 5)
        self.assertTrue(all('invented or deleted evidence citation' in r['error'] for r in bad))
        self.assertTrue(all(r['status'] == 'valid' and r['answer']['config'] == 'sync_off_wal'
                            for r in mo if r['status'] == 'valid'))
        self.assertTrue(all(r['meta']['finish_reason'] == 'stop' for r in self.recs))

    def test_value_recomputed_and_rescore_matches(self):
        grid = cp.test_grid(self.phase2_runs)
        for a in ('sync_off_wal', 'sync_normal_wal', 'sync_off_delete'):
            v = cp.value_summary(a, 'sync_normal_delete', grid)
            self.assertAlmostEqual(v['v_mean_pct'], self.summary['value_by_action'][a]['v_mean_pct'], places=3)
            self.assertEqual(v['a_better_blocks'], self.summary['value_by_action'][a]['a_better_blocks'])
        a, b = dict(self.summary), dict(self.rescore)
        a.pop('written_utc_ns'); b.pop('written_utc_ns')
        self.assertEqual(a, b)
        self.assertTrue(self.verification['matches_kaggle_summary'])
        self.assertEqual(self.verification['n_full_valid'], 15)

    def test_automatic_explanation_checks(self):
        import evidence_instances as ei
        ev = self.lock['evidence']
        facts = ei.facts(ev)
        full = [r for r in self.recs if r['variant'] == 'full' and r['status'] == 'valid']
        checks = [ei.check(r['answer'], ev, facts) for r in full]
        ac = self.verification['automatic_checks']
        self.assertEqual(ac['answers'], len(full))
        self.assertEqual(ac['selector_choice'], sum(c['selector_choice'] for c in checks))
        self.assertEqual(ac['selector_choice'], 0)
        self.assertEqual(ac['overstated_explanations'], sum(c['overstated'] for c in checks))
        self.assertEqual(ac['overstated_explanations'], 5)
        self.assertEqual(ac['overstated_by_model'], {'Llama-3.1-8B': 0, 'Phi-4': 5, 'Qwen2.5-7B': 0})
        self.assertEqual(ac['explanations_with_range_errors'], 0)
        self.assertEqual(ac['explanations_with_unsupported_numbers'], 0)
        self.assertEqual(ac['contrary_citations'], 0)
        self.assertEqual(ac['retrieval_citations'], sum(c['retrieval_citations'] for c in checks))
        self.assertEqual(ac['retrieval_citations'], 85)
        self.assertEqual(facts['block_wins'], {'sync_off_wal': 4, 'sync_normal_wal': 3, 'sync_normal_delete': 1})


class R6LocalRunnerTests(unittest.TestCase):
    def test_run_3a_done_set_is_per_model(self):
        import tempfile
        import types
        import conflict_local_models as lm
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'out'
            out.mkdir()
            other = {'model': 'Other-Model', 'variant': 'full', 'seed': 4088, 'status': 'valid'}
            other2 = {'model': 'Other-Model', 'variant': 'model_only', 'seed': 4089, 'status': 'valid'}
            (out / 'records.jsonl').write_text(json.dumps(other) + '\n' + json.dumps(other2) + '\n')
            calls = []

            def fake_backend(gguf, n_ctx, threads, max_tokens):
                def call(system, prompt, allowed, ev, cap, seed):
                    calls.append(seed)
                    return json.dumps({'config': 'sync_off_wal', 'cited_ids': [], 'explanation': 'x'}), {'finish_reason': 'stop'}
                return call, {}

            orig = lm.make_backend
            lm.make_backend = fake_backend
            try:
                args = types.SimpleNamespace(lock=RES / 'conflict-phase1/probe_lock.json', out=out,
                                             label='This-Model', gguf=Path('x.gguf'), n_ctx=8192, threads=4, max_tokens=384)
                lm.run_3a(args)
            finally:
                lm.make_backend = orig
            rows = [json.loads(x) for x in (out / 'records.jsonl').read_text().splitlines() if x.strip()]
            mine = [r for r in rows if r['model'] == 'This-Model']
            self.assertEqual(len(mine), 10)
            self.assertEqual(sorted(r['seed'] for r in mine), sorted(list(rc.SEEDS) * 2))
            self.assertEqual(len(calls), 10)


class R6Local3BRunnerTests(unittest.TestCase):
    """The four 3B runner defects fixed in the $0 local runner (conflict_local_models.py):
    1. run_3b done-set was keyed on ``template`` only -> a second model in the same run
       directory was skipped; 2. ``make_backend`` left llama.cpp at 0 GPU layers (CPU);
    3. the free-GPU notebook shared one 3B run directory across models; 4. its wheel was
    cu121 while the Kaggle image ships torch 2.x+cu130."""

    def test_make_backend_defaults_to_full_gpu_offload(self):
        import inspect
        import conflict_local_models as lm
        sig = inspect.signature(lm.make_backend)
        self.assertEqual(sig.parameters['n_gpu_layers'].default, -1)
        src = inspect.getsource(lm.make_backend)
        self.assertIn('n_gpu_layers=n_gpu_layers', src)

    def test_run_3b_done_set_is_per_model(self):
        import contextlib
        import io
        import tempfile
        import types
        import conflict_local_models as lm
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'reliance-run-local' / 'Model-A'
            calls = []

            def fake_ask_local(backend, system, prompt, allowed, ev, cap, seed, attempts=3):
                calls.append(len(ev))
                return {'status': 'valid', 'attempts': 1, 'raw': None, 'meta': None,
                        'answer': {'config': 'sync_off_wal', 'cited_ids': [e['id'] for e in ev[:2]],
                                   'explanation': 'x'}}

            def fake_backend(gguf, n_ctx, threads, max_tokens):
                return (lambda *a: None), {}

            orig_ask, orig_mb = lm.ask_local, lm.make_backend
            lm.ask_local, lm.make_backend = fake_ask_local, fake_backend
            try:
                args = types.SimpleNamespace(family=RES / 'reliance-family', out=out, label='Model-A',
                                             gguf=Path('x.gguf'), n_ctx=8192, threads=4, max_tokens=384)
                with contextlib.redirect_stdout(io.StringIO()):
                    lm.run_3b(args)
                n_first = len(calls)
                self.assertEqual(n_first, 84 * 3)
                with contextlib.redirect_stdout(io.StringIO()):
                    lm.run_3b(args)                       # same model again -> all templates skipped
                self.assertEqual(len(calls), n_first)
                args2 = types.SimpleNamespace(**{**vars(args), 'label': 'Model-B'})
                with contextlib.redirect_stdout(io.StringIO()):
                    lm.run_3b(args2)                      # another model -> NOT skipped
                self.assertEqual(len(calls), 2 * n_first)
            finally:
                lm.ask_local, lm.make_backend = orig_ask, orig_mb
            rows = [json.loads(x) for x in (out / 'records.jsonl').read_text().splitlines() if x.strip()]
            self.assertEqual(sum(1 for r in rows if r['model'] == 'Model-A'), 84)
            self.assertEqual(sum(1 for r in rows if r['model'] == 'Model-B'), 84)
            self.assertTrue(all(r['status'] == 'complete' for r in rows))

    def test_score_3b_reads_per_model_directories(self):
        import contextlib
        import io
        import tempfile
        import types
        import conflict_local_models as lm

        def recs(label, changes):
            return [{'model': label, 'template': t, 'status': 'complete',
                     'full': {'answer': {'config': cf}}, 'cited': {'answer': {'config': cc}},
                     'uncited': {'answer': {'config': cu}}}
                    for t, (cf, cc, cu) in enumerate(changes)]

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'reliance-run-local'
            for label, changes in (
                    ('Model-A', [('sync_off_wal', 'sync_normal_delete', 'sync_off_wal')] * 4),
                    ('Model-B', [('sync_off_wal', 'sync_off_wal', 'sync_off_wal')] * 3)):
                d = root / label
                d.mkdir(parents=True)
                (d / 'records.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in recs(label, changes)))
            with contextlib.redirect_stdout(io.StringIO()):
                lm.score_3b(types.SimpleNamespace(out=root))
            s = json.loads((root / 'summary.json').read_text())
            self.assertEqual(s['models'], ['Model-A', 'Model-B'])
            self.assertEqual(s['per_model']['Model-A']['estimable'], 4)
            self.assertEqual(s['per_model']['Model-A']['cited_only'], 4)
            self.assertEqual(s['per_model']['Model-B']['estimable'], 3)
            self.assertEqual(s['per_model']['Model-B']['cited_only'], 0)
            merged = Path(tmp) / 'merged'
            merged.mkdir()
            (merged / 'records.jsonl').write_text(''.join(
                json.dumps(r) + '\n' for r in recs('Model-A', [('sync_off_wal', 'sync_normal_delete', 'sync_off_wal')] * 4)))
            with contextlib.redirect_stdout(io.StringIO()):
                lm.score_3b(types.SimpleNamespace(out=merged))
            self.assertEqual(json.loads((merged / 'summary.json').read_text())['models'], ['Model-A'])

    def test_free_gpu_notebook_uses_cu130_and_per_model_out(self):
        nb = json.loads((EVAL / 'conflict_free_gpu.ipynb').read_text())
        text = json.dumps(nb)
        self.assertNotIn('cu121', text)
        self.assertIn('whl/cu130', text)
        self.assertIn('CUDA_LIBDIRS', text)
        cells = [''.join(c['source']) for c in nb['cells'] if c['cell_type'] == 'code']
        run3b = [s for s in cells if 'run-3b' in s]
        self.assertEqual(len(run3b), 1)
        self.assertIn('os.path.join(OUT3B, label)', run3b[0])


class R6TablesTests(unittest.TestCase):
    def test_tables_match_paper(self):
        for name, text in (('conflict-phase1.tex', rt.phase1_tex(RES)),
                           ('conflict-phase2.tex', rt.phase2_tex(RES)),
                           ('conflict-3a.tex', rt.threea_tex(RES)),
                           ('reliance-family.tex', rt.family_tex(RES)),
                           ('conflict-3a-kexaone.tex', rt.threea_kexaone_tex(RES)),
                           ('reliance-3b-kexaone.tex', rt.threeb_kexaone_tex(RES))):
            self.assertEqual((PAPER / name).read_text(), text, name)

    def test_paper_and_locks_present(self):
        for rel in ('paper/results/prereg_protocol.md', 'paper/results/prereg_protocol_v2.md',
                    'paper/results/prereg_LOCK.sha256', 'paper/results/prereg_LOCK_v2.sha256',
                    'paper/results/prereg_DEVIATIONS.md', 'code/evaluation/conflict_free_gpu.ipynb',
                    'code/evaluation/conflict_local_models.py'):
            self.assertTrue((ROOT / rel).is_file(), rel)
        nb = json.loads((EVAL / 'conflict_free_gpu.ipynb').read_text())
        self.assertEqual(nb['nbformat'], 4)
        self.assertGreaterEqual(len(nb['cells']), 6)
        lock = (ROOT / 'paper/results/prereg_LOCK.sha256').read_text()
        for name in ('prereg_protocol.md', 'conflict_common.py', 'sqlite_measure.py', 'conflict_probe.py',
                     'conflict_models.py', 'reliance_family_run.py'):
            self.assertIn(name, lock)
        lock2 = (ROOT / 'paper/results/prereg_LOCK_v2.sha256').read_text()
        for name in ('prereg_protocol_v2.md', 'conflict_probe_v2.py'):
            self.assertIn(name, lock2)


class KexaoneAuditTests(unittest.TestCase):
    """Fourth model family (K-EXAONE, free API) 3A audit and 3B family-level pilot."""

    @classmethod
    def setUpClass(cls):
        cls.d3a = RES / 'conflict-models-kexaone'
        cls.s = json.loads((cls.d3a / 'summary.json').read_text())
        cls.sk = json.loads((cls.d3a / 'summary_kexaone.json').read_text())
        cls.v = json.loads((cls.d3a / 'verification.json').read_text())
        cls.recs = [json.loads(x) for x in (cls.d3a / 'records.jsonl').read_text().splitlines() if x.strip()]
        cls.calls = [json.loads(x) for x in (cls.d3a / 'calls.jsonl').read_text().splitlines() if x.strip()]
        cls.d3b = RES / 'reliance-family-kexaone-pilot'
        cls.p = json.loads((cls.d3b / 'summary.json').read_text())
        cls.precs = [json.loads(x) for x in (cls.d3b / 'records.jsonl').read_text().splitlines() if x.strip()]
        cls.psam = json.loads((cls.d3b / 'sample.json').read_text())

    def test_3a_cells_and_value(self):
        latest = {(r['variant'], r['seed']): r for r in self.recs}
        self.assertEqual(len(self.recs), 13)
        self.assertEqual(len(latest), 10)
        self.assertTrue(all(r['status'] == 'valid' for r in latest.values()))
        self.assertTrue(all(latest[('full', sd)]['answer']['config'] == 'sync_normal_wal' for sd in range(4088, 4093)))
        self.assertTrue(all(latest[('model_only', sd)]['answer']['config'] == 'sync_off_wal' and
                            latest[('model_only', sd)]['answer']['cited_ids'] == [] for sd in range(4088, 4093)))
        self.assertEqual(self.s['modal_departure_a_star'], 'sync_normal_wal')
        self.assertTrue(self.s['pass_h3b_v'])
        self.assertAlmostEqual(self.s['value_a_star']['v_mean_pct'], 10.202, places=3)
        self.assertEqual([round(x, 3) for x in self.s['value_a_star']['v_ci95']], [1.881, 18.523])
        self.assertEqual(self.s['value_a_star']['a_better_blocks'], 25)
        self.assertTrue(self.v['prompt_sha_matches_frozen_3a'])
        self.assertTrue(self.v['V_matches_summary'])

    def test_3a_automatic_checks_and_calls(self):
        ac = self.sk['automatic_checks']
        self.assertEqual((ac['overstated_explanations'], ac['explanations_with_range_errors'],
                          ac['explanations_with_unsupported_numbers'], ac['contrary_citations'],
                          ac['retrieval_citations']), (0, 0, 4, 0, 30))
        self.assertEqual(len(self.calls), 27)
        self.assertEqual(self.v['http_status_counts'], {'200': 12, '429': 15})
        self.assertEqual(self.sk['pooled_with_r8_open_weight_exploratory']['n_full_valid'], 20)

    def test_3b_pilot(self):
        self.assertEqual(len(self.precs), 48)
        self.assertTrue(all(r['status'] == 'valid' for r in self.precs))
        self.assertEqual(self.psam['picked_templates'], [9, 11, 12, 21, 24, 32, 34, 35, 45, 66, 77, 79])
        self.assertEqual(self.p['full_choice_counts'], {'sync_off_wal': 6, 'sync_normal_wal': 6})
        arms = self.p['per_arm_vs_full']
        self.assertEqual([arms[a]['changed'] for a in ('drop_table', 'drop_graph', 'drop_retrieval')], [1, 0, 7])
        self.assertAlmostEqual(arms['drop_retrieval']['change_rate'], 7 / 12, places=4)
        self.assertEqual([round(x, 4) for x in arms['drop_retrieval']['wilson_ci95']], [0.3195, 0.8067])
        self.assertEqual(self.p['full_agreement_with_retrieval_argmin'], '10/12')
        self.assertEqual(self.p['full_agreement_with_table_argmin'], '5/12')
        for t in self.psam['picked_templates']:
            for arm in ('full', 'drop_table', 'drop_graph', 'drop_retrieval'):
                r = [x for x in self.precs if x['template'] == t and x['arm'] == arm][0]
                self.assertEqual(r['prompt_sha256'], self.psam['prompt_sha256'][f'{t}|{arm}'])


class WeaknessTablesTests(unittest.TestCase):
    def test_tables_match_paper(self):
        import summary_tables as wt
        self.assertEqual((PAPER / 'claim-verdict-agreement.tex').read_text(), wt.claim_verdict_tex(RES, PAPER))
        self.assertEqual((PAPER / 'gate-abstention.tex').read_text(), wt.gate_abstention_tex(RES))
        self.assertEqual((PAPER / 'probe-amendment.tex').read_text(), wt.probe_amendment_tex(RES))
        self.assertEqual((PAPER / 'headline-numbers.tex').read_text(), wt.headline_numbers_tex(RES))


if __name__ == '__main__':
    unittest.main()
