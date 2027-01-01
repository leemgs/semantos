"""Checks for the R15 errata pass on paper #410.

Every asserted number is recomputed from the committed records and held-out
runs (no new model call, no new label, no paid API; nothing under
code/evaluation/results/ is modified):

* the three evidence conditions of the main ten-model audit: 45/50 in each
  (full, no graph, no retrieval), 135/150 pooled calls with identical choices;
* I1 (4 ms): 6 non-default choices, 0/6 optimal, 6/6 valid citations;
* the block-paired decision-value estimand V(a) = -mean_b d_b: -145.0% at
  5 ms, -179.8% at 8 ms, -162.4% pooled over the 20 held-out blocks, and the
  different estimands (ratio of pooled means +119.0%, per-period ratios of
  mean P95 +91.5% / +150.7%);
* the corrected paper sentences and the unique Table 48 row label.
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

SELECTOR = 's50000_aall'
MODELS = ['qwen2.5-7b', 'llama3.1-8b', 'qwen2.5-14b', 'phi-4',
          'api-llama3.3-70b', 'api-qwen3-235b', 'api-deepseek-v3.2',
          'api-nemotron3-ultra-550b', 'api-gemini-3.8-flash', 'api-gemini-3.1-pro']
CONDITIONS = ('full', 'no_graph', 'no_retrieval')


def _records():
    rows = []
    for slug in MODELS:
        for r in json.loads((RES / f'model-audit-{slug}' / 'records.json').read_text()):
            if r.get('variant') in CONDITIONS:
                rows.append((slug, r))
    return rows


class ThreeConditionTests(unittest.TestCase):
    def test_counts_recomputed(self):
        rows = _records()
        by = {c: [r for _, r in rows if r['variant'] == c] for c in CONDITIONS}
        for c in CONDITIONS:
            valid = [r for r in by[c] if r.get('status') == 'valid']
            self.assertEqual((len(by[c]), len(valid), sum(r['answer']['config'] == SELECTOR for r in valid)),
                             (50, 50, 45))
        keys = {c: set() for c in CONDITIONS}
        for slug, r in rows:
            if r.get('status') != 'valid':
                continue
            a = r['answer']
            keys[r['variant']].add(hashlib.sha256(json.dumps(
                [a['config'], a['cited_ids'], a['explanation']]).encode()).hexdigest())
        self.assertEqual(len(keys['full']), 27)
        total = sum(len(by[c]) for c in CONDITIONS)
        opt = sum(r['answer']['config'] == SELECTOR for _, r in rows if r.get('status') == 'valid')
        self.assertEqual((total, opt), (150, 135))
        seqs = defaultdict(set)
        for slug, r in rows:
            if r.get('status') == 'valid':
                seqs[(slug, r['seed'])].add(r['answer']['config'])
        self.assertTrue(all(len(v) == 1 for v in seqs.values()))

    def test_summary_and_paper(self):
        s = json.loads((RES / 'r15-consistency' / 'summary.json').read_text())['three_condition_calls']
        self.assertEqual((s['total_calls'], s['total_optimal'], s['total_valid'], s['pct_optimal']),
                         (150, 135, 150, 90.0))
        self.assertTrue(s['choices_identical_across_conditions'])
        self.assertEqual(s['non_optimal_by_model'], {'llama3.1-8b': 15})
        self.assertEqual(s['full_context'], {'calls': 50, 'optimal': 45, 'distinct': 27})
        body = (PAPER / '050-results.tex').read_text()
        self.assertIn('45/50 full-context calls, 26/27 distinct answers (App.~\\ref{app:denominators})', body)
        self.assertIn('under all three evidence conditions (full, no graph and no retrieval) 135/150 calls, 45/50 each, same choices', body)


class I1Tests(unittest.TestCase):
    def test_recomputed(self):
        recs = [json.loads(x) for x in (RES / 'evidence-instances' / 'records.jsonl').read_text().splitlines()
                if x.strip()]
        rows = [r for r in recs if r.get('instance') == '4ms' and r.get('status') == 'valid']
        nd = [r for r in rows if r['answer']['config'] != SELECTOR]
        self.assertEqual((len(rows), len(nd)), (30, 6))
        self.assertEqual({r['answer']['config'] for r in nd}, {'s50000_aone'})
        valid = 0
        for r in nd:
            ctx = json.loads(r['prompt']) if isinstance(r['prompt'], str) else r['prompt']
            ids = {e['id'] for e in ctx['evidence']}
            valid += all(c in ids for c in r['answer']['cited_ids'])
        self.assertEqual(valid, 6)
        s = json.loads((RES / 'r15-consistency' / 'summary.json').read_text())['i1_non_default']
        self.assertEqual((s['non_default'], s['non_default_optimal'], s['valid_citations']), (6, 0, 6))

    def test_paper_statement(self):
        body = (PAPER / '050-results.tex').read_text()
        self.assertIn('Across kernel instances I1--I3 the promises stay decoupled', body)
        self.assertNotIn('five non-default choices are 0/5 optimal yet', body)
        # the main-audit Llama-3.1-8B 0/5 sentence in Appendix I is a different (correct) statement
        app = (PAPER / '110-appendix.tex').read_text()
        self.assertIn("the six non-default answers cite only the competitor's runs (36 of 36)", app)
        self.assertIn('The five non-default choices (Llama-3.1-8B, \\texttt{s50000\\_aone}) are 0/5 optimal', app)
        self.assertIn('I1 non-default choice & 6 & 0/6 & 6/6', (PAPER / 'nondefault-subset.tex').read_text())


class EstimandTests(unittest.TestCase):
    def _blocks(self):
        rows = [json.loads(x) for x in (RES / 'controlled-2026-09-26' / 'runs.jsonl').read_text().splitlines()
                if x.strip()]
        test = defaultdict(dict)
        for r in rows:
            if r.get('role') == 'test':
                test[(r['period_ns'] // 1000000, r['block'])][r['name']] = _quantile(r['events'])
        return test

    def test_recomputed(self):
        test = self._blocks()
        keys = sorted(test)
        self.assertEqual(len(keys), 20)
        d = [100.0 * (test[k]['s50000_aone'] - test[k][SELECTOR]) / test[k][SELECTOR] for k in keys]
        self.assertAlmostEqual(statistics.mean(d), 162.38, places=2)
        self.assertAlmostEqual(statistics.stdev(d) * 2.093 / math.sqrt(20), 90.31, places=2)
        d5 = [100.0 * (test[k]['s50000_aone'] - test[k][SELECTOR]) / test[k][SELECTOR] for k in keys if k[0] == 5]
        self.assertAlmostEqual(statistics.mean(d5), 144.96, places=2)
        means = {n: statistics.mean(test[k][n] for k in keys) for n in ('s50000_aall', 's50000_aone')}
        self.assertEqual((round(means[SELECTOR], 2), round(means['s50000_aone'], 2)), (167.74, 367.33))
        self.assertAlmostEqual(100 * (means['s50000_aone'] - means[SELECTOR]) / means[SELECTOR], 118.99, places=2)
        m5 = [statistics.mean(test[k][n] for k in keys if k[0] == 5) for n in (SELECTOR, 's50000_aone')]
        self.assertAlmostEqual(100 * (m5[1] - m5[0]) / m5[0], 91.5, places=1)

    def test_summary_and_captions(self):
        e = json.loads((RES / 'r15-consistency' / 'summary.json').read_text())['estimands']
        self.assertEqual((e['kernel_5ms']['V_pct'], e['kernel_8ms']['V_pct'], e['kernel_pooled20']['V_pct']),
                         (-145.0, -179.8, -162.4))
        self.assertEqual(e['kernel_pooled20']['V_ci95'], [-252.7, -72.1])
        self.assertEqual(e['ratio_of_pooled_means_pct'], 118.99)
        self.assertEqual((e['ratio_of_mean_p95_pct']['5ms']['ratio_pct'],
                          e['ratio_of_mean_p95_pct']['8ms']['ratio_pct']), (91.5, 150.7))
        body = (PAPER / '050-results.tex').read_text()
        app = (PAPER / '110-appendix.tex').read_text()
        self.assertIn('the block-paired mean $V(a)=\\mathrm{mean}_b\\,100\\times(1-\\ell_b(\\text{chosen})/\\ell_b(\\text{control}))$', body)
        self.assertIn('block-paired $V=-145\\pm125\\%$, $-180\\pm156\\%$', body)
        self.assertIn('mean over the 20 held-out blocks of the per-block paired percent difference $d_b=100(\\ell_b(a)-\\ell_b(s))/\\ell_b(s)$', app)
        self.assertIn('$V(a)=-\\bar d$', app)
        self.assertIn('+119.0\\%', app)
        self.assertIn('$+91.5\\%$ at 5\\,ms and $+150.7\\%$ at 8\\,ms', app)
        self.assertIn('in tables its percent is the block-paired mean', (PAPER / 'notation.tex').read_text())
        self.assertNotIn('change $100\\times(1-\\text{chosen}/\\text{control})$', body)

    def test_table48_row_label_unique(self):
        tex = (PAPER / 'scope-power.tex').read_text()
        self.assertNotIn('Kernel pooled 20', tex)
        self.assertIn('Kernel pooled & 20 & 162.4 $\\pm$ 90.3', tex)
        self.assertEqual(tex.count('Kernel pooled &'), 2)


if __name__ == '__main__':
    unittest.main()
