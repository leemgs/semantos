"""Checks for the trivial gate-baseline audit (gate_baseline_audit.py).

Baselines are deterministic checkers (number-only, keyword-only, lexical
overlap) scored on the 432-statement stress benchmark and the three
human-labelled sets; gate numbers come from the committed summaries.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT / 'paper'
EVAL = ROOT / 'code/evaluation'
sys.path.insert(0, str(EVAL))

import gate_baseline_audit as gba  # noqa: E402


class GateBaselineAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = gba.evaluate(EVAL / 'results', PAPER)
        cls.ds = cls.res['datasets']

    def test_number_only_checker(self):
        ev = [{'id': 'training-table', 'kind': 'table',
               'values': {'a': 10.5, 'b': 20.25}},
              {'id': 'r0', 'kind': 'retrieval', 'config': 'a', 'p95_us': 12.345}]
        self.assertFalse(gba.number_only_flag('Config a has a P95 of 10.5 us.', ev))
        self.assertFalse(gba.number_only_flag('Config a has a P95 of 12.35 us.', ev))  # rounding at 2 dp
        self.assertTrue(gba.number_only_flag('Config a has a P95 of 99.9 us.', ev))
        self.assertFalse(gba.number_only_flag('No numbers here.', ev))

    def test_keyword_and_overlap(self):
        self.assertTrue(gba.keyword_only_flag('It consistently achieves the lowest P95.'))
        self.assertTrue(gba.keyword_only_flag('A significantly lower mean.'))
        self.assertFalse(gba.keyword_only_flag('In retrieval block 0 a has a P95 of 10.5 us.'))
        self.assertAlmostEqual(gba.jaccard('a b c', 'b c d'), 0.5)
        self.assertEqual(gba.auroc([0.9, 0.8, 0.1, 0.2], [True, True, False, False]), 1.0)

    def test_gate_numbers_match_committed_summaries(self):
        g = {k: v['gate'] for k, v in self.ds.items()}
        self.assertEqual(g['stress432']['confusion'], {'tp': 192, 'fp': 11, 'fn': 24, 'tn': 205})
        self.assertAlmostEqual(g['stress432']['kappa'], 0.838, places=3)
        self.assertAlmostEqual(g['stress432']['tpr'], 0.8889, places=4)
        self.assertAlmostEqual(g['stress432']['fpr'], 0.0509, places=4)
        self.assertEqual(g['blind60']['confusion'], {'tp': 30, 'fp': 3, 'fn': 0, 'tn': 27})
        self.assertAlmostEqual(g['blind60']['kappa'], 0.90, places=3)
        self.assertEqual(g['taskb27']['confusion'], {'tp': 14, 'fp': 1, 'fn': 0, 'tn': 12})
        self.assertAlmostEqual(g['taskb27']['kappa'], 0.9256, places=3)
        self.assertEqual(g['unseen38']['confusion'], {'tp': 22, 'fp': 2, 'fn': 4, 'tn': 10})
        self.assertAlmostEqual(g['unseen38']['kappa'], 0.6503, places=3)

    def test_baselines(self):
        n = {k: v['number_only'] for k, v in self.ds.items()}
        w = {k: v['keyword_only'] for k, v in self.ds.items()}
        self.assertEqual((n['stress432']['tp'], n['stress432']['fp'],
                          n['stress432']['fn'], n['stress432']['tn']), (24, 128, 192, 88))
        self.assertAlmostEqual(n['stress432']['kappa'], -0.4815, places=3)
        self.assertEqual((w['stress432']['tp'], w['stress432']['fp']), (120, 48))
        self.assertAlmostEqual(w['stress432']['kappa'], 0.3333, places=3)
        self.assertEqual((n['blind60']['tp'], n['blind60']['fp'],
                          n['blind60']['fn'], n['blind60']['tn']), (18, 11, 12, 19))
        self.assertAlmostEqual(n['blind60']['kappa'], 0.2333, places=3)
        self.assertAlmostEqual(w['blind60']['kappa'], 0.0333, places=3)
        self.assertEqual((n['taskb27']['tp'], n['taskb27']['fp']), (9, 3))
        self.assertAlmostEqual(n['taskb27']['kappa'], 0.4098, places=3)
        self.assertEqual(w['taskb27']['kappa'], 0.0)
        self.assertEqual((n['unseen38']['tp'], n['unseen38']['fp']), (16, 2))
        self.assertAlmostEqual(n['unseen38']['kappa'], 0.3804, places=3)
        self.assertEqual(w['unseen38']['kappa'], 0.0)
        au = {k: v['lexical_jaccard']['auroc'] for k, v in self.ds.items()}
        self.assertEqual(au, {'stress432': 0.3909, 'blind60': 0.5544,
                              'taskb27': 0.6868, 'unseen38': 0.3269})

    def test_tex_table(self):
        t = gba.tex_table(self.res)
        self.assertIn('Frozen gate', t)
        self.assertIn('Lexical Jaccard (AUROC)', t)
        self.assertIn('-0.48', t)


if __name__ == '__main__':
    unittest.main()
