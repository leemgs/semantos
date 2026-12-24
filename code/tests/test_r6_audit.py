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

import r6_common as rc  # noqa: E402
import r6_conflict_probe as cp  # noqa: E402
import r6_reliance_run as rr  # noqa: E402
import r6_tables as rt  # noqa: E402


def _json(name):
    return json.loads((RES / name).read_text())


class R6ConflictRegimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p1 = _json('r6-conflict-phase1/phase1.json')
        cls.p1v2 = _json('r6-conflict-phase1/phase1_v2.json')
        cls.lock = _json('r6-conflict-phase1/probe_lock.json')
        cls.p2 = _json('r6-conflict-phase2/phase2.json')
        cls.explore10 = [json.loads(x) for x in (RES / 'r6-conflict-h2-explore/w10/runs.jsonl').read_text().splitlines() if x.strip()]
        cls.explore100 = [json.loads(x) for x in (RES / 'r6-conflict-h2-explore/w100/runs.jsonl').read_text().splitlines() if x.strip()]
        cls.phase2_runs = [json.loads(x) for x in (RES / 'r6-conflict-phase2/runs.jsonl').read_text().splitlines() if x.strip()]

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
        recs = [json.loads(x) for x in (RES / 'r6-conflict-models/records.jsonl').read_text().splitlines() if x.strip()]
        self.assertEqual(len(recs), 60)
        self.assertTrue(all(r['status'] == 'invalid' for r in recs))
        self.assertTrue(all(r.get('meta') is None for r in recs))
        self.assertFalse((RES / 'r6-api-spend/ledger.json').exists())


class R6RelianceFamilyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.templates = [json.loads(x) for x in (RES / 'r6-reliance-family/templates.jsonl').read_text().splitlines() if x.strip()]
        cls.runs = [json.loads(x) for x in (RES / 'r6-reliance-family/runs.jsonl').read_text().splitlines() if x.strip()]
        cls.plan = _json('r6-reliance-family/plan.json')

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


class R6TablesTests(unittest.TestCase):
    def test_tables_match_paper(self):
        for name, text in (('r6-conflict-phase1.tex', rt.phase1_tex(RES)),
                           ('r6-conflict-phase2.tex', rt.phase2_tex(RES)),
                           ('r6-reliance-family.tex', rt.family_tex(RES))):
            self.assertEqual((PAPER / name).read_text(), text, name)

    def test_paper_and_locks_present(self):
        for rel in ('paper/results/r6_prereg_protocol.md', 'paper/results/r6_prereg_protocol_v2.md',
                    'paper/results/r6_prereg_LOCK.sha256', 'paper/results/r6_prereg_LOCK_v2.sha256',
                    'paper/results/r6_prereg_DEVIATIONS.md', 'code/evaluation/r6_free_gpu.ipynb',
                    'code/evaluation/r6_local_models.py'):
            self.assertTrue((ROOT / rel).is_file(), rel)
        nb = json.loads((EVAL / 'r6_free_gpu.ipynb').read_text())
        self.assertEqual(nb['nbformat'], 4)
        self.assertGreaterEqual(len(nb['cells']), 6)
        lock = (ROOT / 'paper/results/r6_prereg_LOCK.sha256').read_text()
        for name in ('r6_prereg_protocol.md', 'r6_common.py', 'r6_sqlite_measure.py', 'r6_conflict_probe.py',
                     'r6_conflict_models.py', 'r6_reliance_run.py'):
            self.assertIn(name, lock)
        lock2 = (ROOT / 'paper/results/r6_prereg_LOCK_v2.sha256').read_text()
        for name in ('r6_prereg_protocol_v2.md', 'r6_conflict_probe_v2.py'):
            self.assertIn(name, lock2)


if __name__ == '__main__':
    unittest.main()
