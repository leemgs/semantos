"""Checks for the R14 strengthening pass on paper #410.

Every asserted number is recomputed from the committed records and summaries
(no new model call, no new label, no paid API; nothing under
code/evaluation/results/ is modified):

* selector regret rho on the kernel grid: pooled rho = 0 (upper 95% bound 0),
  nearest rival +162.4% [72.1, 252.7], block bootstrap 20,000/20,000, block
  winners 17/20, block-mean regret 2.1%, the three exception blocks;
* 50 full-context calls = 27 distinct answers (local 20/4, hosted 30/23),
  optimal 45/50 vs 26/27, Wilson intervals, one-sided, chosen retrieval runs;
* the co-primary label wording, the kappa target (verified labels), the
  citing-behaviour-selected estimable subset, the single-host scope in title
  and abstract, the second-host Proposition 7 check (V <= rho = 21.562%),
  the notation table, and the ethics transparency sentences.
"""
import hashlib
import json
import math
import statistics
import sys
import unittest
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT / 'paper'
EVAL = ROOT / 'code/evaluation'
RES = EVAL / 'results'
sys.path.insert(0, str(EVAL))

from controlled_kernel import quantile as _quantile  # noqa: E402

MODELS = ['qwen2.5-7b', 'llama3.1-8b', 'qwen2.5-14b', 'phi-4', 'api-llama3.3-70b',
          'api-qwen3-235b', 'api-deepseek-v3.2', 'api-nemotron3-ultra-550b',
          'api-gemini-3.8-flash', 'api-gemini-3.1-pro']
SELECTOR = 's50000_aall'


def _body():
    return ''.join((PAPER / f).read_text() for f in
                   ('010-introduction.tex', '040-protocol.tex', '050-results.tex',
                    '060-discussion.tex', '100-conclusion.tex', '085-ethics.tex'))


def _abstract_words():
    s = (PAPER / '005-abstract.tex').read_text()
    t = s.replace('\\begin{abstract}', '').replace('\\end{abstract}', '')
    for a, b in (('$\\varepsilon>0$', 'ε>0'), ('\\%', '%'), ('$\\rho>0$', 'ρ>0'),
                 ('--', '–'), ('$\\kappa=0.90$', 'κ=0.90'), ('~', ' '), ('\\', '')):
        t = t.replace(a, b)
    return len(t.split())


def _test_blocks():
    rows = [json.loads(x) for x in (RES / 'controlled-2026-09-26' / 'runs.jsonl').read_text().splitlines()
            if x.strip()]
    test = defaultdict(dict)
    for r in rows:
        if r.get('role') == 'test':
            test[(r['period_ns'] // 1000000, r['block'])][r['name']] = _quantile(r['events'])
    return test


class RhoDefinitionTests(unittest.TestCase):
    def test_pooled_and_block_level_regret(self):
        test = _test_blocks()
        keys = sorted(test)
        names = sorted(test[keys[0]])
        means = {n: statistics.mean(test[k][n] for k in keys) for n in names}
        self.assertEqual(len(keys), 20)
        self.assertEqual(min(names, key=means.get), SELECTOR)
        self.assertEqual(round(means[SELECTOR], 2), 167.74)
        self.assertEqual(round(means['s50000_aone'], 2), 367.33)
        d = [100.0 * (test[k]['s50000_aone'] - test[k][SELECTOR]) / test[k][SELECTOR] for k in keys]
        self.assertEqual(round(statistics.mean(d), 2), 162.38)
        winners = defaultdict(int)
        reg = []
        for k in keys:
            b = test[k]
            winners[min(b, key=b.get)] += 1
            reg.append(100.0 * (b[SELECTOR] - min(b.values())) / b[SELECTOR])
        self.assertEqual(dict(winners), {'s50000_aall': 17, 's50000_aone': 3})
        self.assertEqual(round(statistics.mean(reg), 2), 2.1)
        self.assertEqual([round(x, 2) for x in reg if x > 0], [16.31, 18.39, 7.28])
        self.assertEqual(round(sum(x for x in reg if x > 0) / 3, 2), 13.99)

    def test_summary_file_matches(self):
        s = json.loads((RES / 'rho-def' / 'summary.json').read_text())
        self.assertEqual(s['pooled']['rho_point_pct'], 0.0)
        self.assertEqual(s['pooled']['rho_upper95_pct'], 0.0)
        self.assertEqual(s['pooled']['bootstrap']['selector_best_share'], 1.0)
        self.assertEqual(s['pooled']['bootstrap']['reps'], 20000)
        self.assertEqual(s['pooled']['nearest_rival_ci_pct'], [72.1, 252.7])
        self.assertEqual(s['block_level']['ci_pct'], [-0.46, 4.66])
        self.assertEqual(s['robustness']['leave_one_block_out_selector_best'], '20/20')
        self.assertEqual(s['robustness']['excluding_exception_blocks']['means_us']['s50000_aall'], 147.15)

    def test_paper_states_rho_definition_interval_and_condition(self):
        body = (PAPER / '050-results.tex').read_text()
        app = (PAPER / '110-appendix.tex').read_text()
        self.assertIn('$\\rho=\\ell(s(E))-\\min_a\\ell(a)=0$', body)
        self.assertIn('nearest rival $+162.4\\pm90.3\\%$ worse, 95\\% CI 72.1--252.7', body)
        self.assertIn('block winner in only 17/20 blocks (selector error 3/20; mean block regret 2.1\\% of its P95; App.~\\ref{app:rho})', body)
        self.assertIn('Proposition~\\ref{prop:epsilon}(iii) applies: $\\rho=0$ makes zero added value a tautological ceiling by construction', body)
        self.assertIn('\\label{app:rho}', app)
        self.assertIn('tab:rho', app)
        self.assertIn('rho\\_def\\_audit.py', app)
        self.assertIn('20,000 resamples', app)
        self.assertIn('the pooled $\\ell$, where $\\rho=0$ holds', app)
        self.assertIn('not the selector regret $\\rho$', app)
        self.assertIn('nonnegative by definition', app)
        self.assertNotIn('negative measured regret', app)


class DistinctAnswerTests(unittest.TestCase):
    def _rows(self):
        rows = []
        for m in MODELS:
            for r in json.loads((RES / f'model-audit-{m}' / 'records.json').read_text()):
                if r.get('variant') == 'full' and r.get('status') == 'valid' and isinstance(r.get('answer'), dict):
                    a = r['answer']
                    key = hashlib.sha256(json.dumps([a.get('config'), a.get('cited_ids'), a.get('explanation')]).encode()).hexdigest()
                    rows.append((m, a.get('config'), a.get('cited_ids', []), key))
        return rows

    def test_calls_and_distinct(self):
        rows = self._rows()
        self.assertEqual(len(rows), 50)
        distinct = {}
        for m, c, cited, k in rows:
            distinct.setdefault(k, (m, c, cited))
        self.assertEqual(len(distinct), 27)
        self.assertEqual(sum(1 for m, c, _ in distinct.values() if c == SELECTOR), 26)
        self.assertEqual(sum(1 for m, c, _c, _k in rows if c == SELECTOR), 45)
        local = [k for m, c, cited, k in rows if not m.startswith('api-')]
        hosted = [k for m, c, cited, k in rows if m.startswith('api-')]
        self.assertEqual((len(local), len(set(local))), (20, 4))
        self.assertEqual((len(hosted), len(set(hosted))), (30, 23))

    def test_summary_and_wilson(self):
        s = json.loads((RES / 'label-denominator' / 'summary.json').read_text())
        self.assertEqual(s['distinct_answers']['optimal_wilson'], [0.8172, 0.9934])
        self.assertEqual(s['calls']['optimal_wilson'], [0.7864, 0.9565])
        self.assertEqual((s['calls']['one_sided'], s['distinct_answers']['one_sided']), (46, 26))
        self.assertEqual((s['distinct_answers']['retrieval_chosen'], s['distinct_answers']['retrieval_citations']), (134, 136))
        self.assertEqual(s['models_optimal'], {'call_based': 9, 'distinct_based': 9, 'n_models': 10})
        self.assertEqual(s['claims'], {'audited_claims': 97, 'distinct_full_context_explanations': 27})

    def test_paper_reports_both_denominators(self):
        body = (PAPER / '050-results.tex').read_text()
        app = (PAPER / '110-appendix.tex').read_text()
        self.assertIn('45/50 full-context calls, 26/27 distinct answers (App.~\\ref{app:denominators})', body)
        self.assertIn('\\label{app:denominators}', app)
        self.assertIn('tab:denominators', app)
        self.assertIn('label\\_denominator\\_audit.py', app)
        self.assertIn('26/27 distinct answers (96.3\\%', app)
        self.assertIn('134/136 (98.5\\%)', app)


class CoPrimaryAndInterpretationTests(unittest.TestCase):
    def test_co_primary_wording(self):
        ab = (PAPER / '005-abstract.tex').read_text()
        body = _body()
        app = (PAPER / '110-appendix.tex').read_text()
        self.assertIn('blind non-author majority: 85.2\\%', ab)
        self.assertIn('45/50 full-context answers choose the optimum and all 50 cite schema-valid IDs', ab)
        self.assertIn('non-author majority 36/97, co-primary', body)
        self.assertIn('as a co-primary estimate alongside the verified 41/97', app)

    def test_kappa_target_and_selection_bias(self):
        proto = (PAPER / '040-protocol.tex').read_text()
        body = (PAPER / '050-results.tex').read_text()
        app = (PAPER / '110-appendix.tex').read_text()
        self.assertIn('Three blind non-author annotators ($\\kappa=0.92$, $0.86$, $0.89$ vs.\\ verified) are the independent check', proto)
        self.assertIn('agreement with the verified labels $\\kappa=0.92$, $0.86$, $0.89$', body)
        self.assertIn('the estimable five are a citing-behaviour-selected subset', body)
        self.assertIn('between 1/10 and 6/10', app)

    def test_abstract_within_200_words(self):
        self.assertLessEqual(_abstract_words(), 200)


class ScopeTheoryTransparencyTests(unittest.TestCase):
    def test_title_scope_and_second_host_qualifier(self):
        title = (PAPER / '000-title.tex').read_text()
        ab = (PAPER / '005-abstract.tex').read_text()
        body = _body()
        self.assertIn('Single-Host Kernel Task', title)
        self.assertIn('single-host, four-label kernel task', ab)
        self.assertIn('in a post-hoc second-host regime the gain over an equally informed retrieval-mean control is $+3.9\\%$ (95\\% CI $-6.0$ to $+13.8$)', ab)
        self.assertIn('single host, four labels', body)
        self.assertIn('one qualifies (W100-j7; five full-evidence answers per model: 3$\\times$5 open-weight, K-EXAONE 5)', body)

    def test_forward_citation_removed(self):
        intro = (PAPER / '010-introduction.tex').read_text()
        self.assertNotIn('Table~\\ref{tab:regime-comparison}', intro)
        self.assertNotIn('Appendix~\\ref{app:epsilon}', intro)
        self.assertIn('Proposition~\\ref{prop:percitation}', intro)

    def test_second_host_prop7(self):
        ph2 = json.loads((RES / 'conflict-phase2' / 'phase2.json').read_text())
        rho = ph2['rho']['rho_pct']
        self.assertAlmostEqual(rho, 21.562, places=6)
        vs = {k: v['v_mean_pct'] for k, v in ph2['value_by_action'].items()}
        self.assertAlmostEqual(vs['sync_off_wal'], 16.986, places=6)
        self.assertAlmostEqual(vs['sync_normal_wal'], 10.202, places=6)
        self.assertAlmostEqual(vs['sync_off_delete'], 3.865, places=6)
        for v in vs.values():
            self.assertLessEqual(v, rho)
        self.assertEqual(round(rho / 2, 1), 10.8)
        app = (PAPER / '110-appendix.tex').read_text()
        self.assertIn('Proposition~\\ref{prop:epsilon} at the second host', app)
        self.assertIn('+16.99\\%', app)
        self.assertIn('+10.20\\%', app)
        self.assertIn('\\varepsilon\\ge\n\\rho/2=10.8\\%', app)

    def test_notation_table_and_model_audit_codes(self):
        app = (PAPER / '110-appendix.tex').read_text()
        proto = (PAPER / '040-protocol.tex').read_text()
        self.assertIn('notation in Table~\\ref{tab:notation}', proto)
        self.assertIn('\\label{tab:notation}', app)
        self.assertIn('\\input{notation.tex}', app)
        table = (PAPER / 'model-audit.tex').read_text()
        self.assertNotIn('50/1', table)
        self.assertNotIn('1m/all', table)
        self.assertIn('\\texttt{s50000\\_aall}', table)

    def test_ethics_transparency(self):
        body = _body()
        self.assertIn('All three non-author annotators were unpaid volunteers (fellow researchers)', body)
        self.assertIn("their non-author status rests on the authors' confirmation, not an independent identity audit", body)
        self.assertIn('identities, qualifications and working process were not recorded or verified', body)
        self.assertIn('not relicensed beyond them', body)


if __name__ == '__main__':
    unittest.main()
