"""Checks for the R13 errata pass on paper #410.

Every asserted number is recomputed from the committed raw records and
summaries (no new model call, no new label, no paid API; nothing under
code/evaluation/results/ is modified):

* kernel pooled selector regret (rho = 0 on the pooled held-out mean P95) and
  the block-level selector error (3/20 blocks; the rival wins 3/20 and is
  worse on the paired mean by 162.4 +/- 90.3 %);
* citation denominators (285 total citations = 260 retrieval runs + 25
  training-table items; 252/260 = 96.9 % retrieval, 88.4 % of all 285);
* SQLite Task B rater counts (first non-author annotator 14, second author
  reading 19, gate flags 15, gate agreement 26/27 and 17/27);
* the 0/27 blind cell's Clopper-Pearson (12.8 %) and Wilson (12.5 %) upper
  bounds;
* the corrected paper sentences and the trimmed Limitations (ARR 2.c).
"""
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


def _kernel_pooled():
    rows = [json.loads(x) for x in (RES / 'controlled-2026-09-26' / 'runs.jsonl').read_text().splitlines()
            if x.strip()]
    test = defaultdict(dict)
    for r in rows:
        if r.get('role') == 'test':
            test[(r['period_ns'] // 1000000, r['block'])][r['name']] = _quantile(r['events'])
    names = sorted({n for b in test.values() for n in b})
    means = {n: statistics.mean(b[n] for b in test.values()) for n in names}
    winners = defaultdict(int)
    for b in test.values():
        winners[min(b, key=b.get)] += 1
    diffs = [100.0 * (b['s50000_aone'] - b['s50000_aall']) / b['s50000_aall'] for b in test.values()]
    mean = statistics.mean(diffs)
    half = 2.093 * statistics.stdev(diffs) / math.sqrt(len(diffs))  # t_{.975, 19}
    return names, means, dict(winners), (mean, half), len(test)


def _citation_counts():
    total = retrieval = chosen = table = 0
    for d in MODELS:
        recs = json.loads((RES / f'model-audit-{d}' / 'records.json').read_text())
        for r in recs:
            if r.get('variant') != 'full' or r.get('status') != 'valid' or not isinstance(r.get('answer'), dict):
                continue
            ctx = json.loads(r['prompt']) if isinstance(r['prompt'], str) else r['prompt']
            ids = {e.get('id') for e in ctx.get('evidence', [])}
            cfg = r['answer'].get('config')
            for c in r['answer'].get('cited_ids', []):
                assert c in ids
                total += 1
                if c.startswith('retrieval-'):
                    retrieval += 1
                    chosen += int(c.endswith('-' + str(cfg)))
                elif c == 'training-table':
                    table += 1
    return total, retrieval, chosen, table


class KernelRegretTests(unittest.TestCase):
    def test_pooled_regret_zero_and_block_error_three(self):
        names, means, winners, (mean, half), nblocks = _kernel_pooled()
        self.assertEqual(nblocks, 20)
        self.assertEqual(min(means, key=means.get), 's50000_aall')
        self.assertEqual(winners, {'s50000_aall': 17, 's50000_aone': 3})
        self.assertEqual(round(mean, 1), 162.4)
        self.assertEqual(round(half, 1), 90.3)

    def test_paper_states_pooled_regret_separately_from_block_error(self):
        body = (PAPER / '050-results.tex').read_text()
        app = (PAPER / '110-appendix.tex').read_text()
        self.assertIn("mean P95 is lowest: $\\rho=\\ell(s(E))-\\min_a\\ell(a)=0$", body)
        self.assertIn('block winner in only 17/20 blocks (selector error 3/20; mean block regret 2.1\\% of its P95; App.~\\ref{app:rho})', body)
        self.assertIn('nearest rival $+162.4\\pm90.3\\%$ worse, 95\\% CI 72.1--252.7; Table~\\ref{tab:scope-power}', body)
        self.assertNotIn('negative measured regret', app)
        self.assertIn('pooled mean P95 is the lowest ($\\rho=0$)', app)
        self.assertIn('block-level selector error 3/20', app)


class CitationDenominatorTests(unittest.TestCase):
    def test_counts(self):
        total, retrieval, chosen, table = _citation_counts()
        self.assertEqual((total, retrieval, chosen, table), (285, 260, 252, 25))
        self.assertAlmostEqual(100 * chosen / retrieval, 96.9, places=1)
        self.assertAlmostEqual(100 * chosen / total, 88.4, places=1)

    def test_paper_reports_both_denominators(self):
        body = (PAPER / '050-results.tex').read_text()
        self.assertIn('have 285 citations: 260 retrieval runs (252, 96.9\\%, of the chosen configuration; '
                      '88.4\\% of all 285;', body)
        self.assertIn('25 training-table items', body)
        self.assertNotIn('252 (97\\%)', body)


class TaskBAndIntervalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.g = json.loads((RES / 'gate-modes' / 'summary.json').read_text())['sets']
        cls.b = json.loads((RES / 'blind-extension' / 'summary.json').read_text())['taskb']

    def test_rater_and_gate_counts(self):
        self.assertEqual((self.b['iaa_first_vs_second']['first_yes'],
                          self.b['iaa_first_vs_second']['second_yes']), (14, 19))
        f1 = self.g['sqlite_taskb_first']['detection']
        f2 = self.g['sqlite_taskb_second']['detection']
        self.assertEqual((f1['flagged'], f2['flagged']), (15, 15))
        self.assertEqual((self.b['gate_vs_first']['accuracy_count'],
                          self.b['gate_vs_second']['accuracy_count']), (26, 17))
        self.assertEqual(round(self.b['gate_vs_first']['kappa'], 2), 0.93)
        self.assertEqual(round(self.b['gate_vs_second']['kappa'], 2), 0.22)

    def test_zero_of_27_bounds(self):
        cell = self.g['blind60']['abstain']['served_error_rate']
        self.assertEqual(round(100 * cell['cp95'][1], 1), 12.8)
        self.assertEqual(round(100 * cell['wilson95'][2], 1), 12.5)

    def test_paper_sentences(self):
        body = (PAPER / '050-results.tex').read_text()
        app = (PAPER / '110-appendix.tex').read_text()
        self.assertIn('On Task B the first non-author annotator flags 14 of 27 (including S06, which the author\'s verified reading passes) and the second (author) reading 19; '
                      'the gate flags 15, agreeing with the first on 26/27 ($\\kappa=0.93$) and the '
                      'second on 17 (63.0\\%, $\\kappa=0.22$', body)
        self.assertNotIn('gate flags 19 against 14', body)
        self.assertIn('the 0/27 blind cell has a Clopper--Pearson 95\\% upper bound of 12.8\\% (Wilson 12.5\\%)', app)


class LimitationsTwoCTests(unittest.TestCase):
    def test_appendix_only_results_removed_from_limitations(self):
        lim = (PAPER / '090-limitations.tex').read_text()
        self.assertNotIn('splitting the table itself changed one local model', lim)
        self.assertNotIn('on the unseen items agreement is higher', lim)
        self.assertNotIn('trails the literal gate on a few blind items', lim)
        self.assertIn('not uniformly better than the literal gate', lim)
        self.assertNotIn('\\%', lim)
        self.assertNotIn('\\kappa', lim)


if __name__ == '__main__':
    unittest.main()
