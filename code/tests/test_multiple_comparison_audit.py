"""Checks for the multiplicity adjustment audit (multiple_comparison_audit.py).

Every p value is recomputed from the committed result files; Holm-Bonferroni
and Benjamini-Hochberg adjusted values are checked on textbook vectors and on
the paper's 15-test primary family and 39-test all-quoted family.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT / 'paper'
EVAL = ROOT / 'code/evaluation'
sys.path.insert(0, str(EVAL))

import multiple_comparison_audit as mca  # noqa: E402


class MultipleComparisonAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = mca.evaluate(EVAL / 'results')
        cls.fam = cls.res['families']
        cls.by_id = {t['id']: t for t in cls.res['tests']}

    def test_holm_and_bh_on_textbook_vector(self):
        # p = (.01, .04, .03, .002); textbook Holm: .03, .06, .06, .008
        self.assertEqual([round(x, 6) for x in mca.holm_adjust([0.01, 0.04, 0.03, 0.002])],
                         [0.03, 0.06, 0.06, 0.008])
        # monotone BH step-up: .02, .04, .04, .008
        self.assertEqual([round(x, 6) for x in mca.bh_adjust([0.01, 0.04, 0.03, 0.002])],
                         [0.02, 0.04, 0.04, 0.008])
        # adjusted values are capped at 1
        self.assertEqual(mca.holm_adjust([0.9, 0.95]), [1.0, 1.0])
        self.assertEqual(mca.bh_adjust([0.9, 0.95]), [0.95, 0.95])
        # ties are all adjusted to the same value
        h = mca.holm_adjust([0.02, 0.02, 0.02])
        b = mca.bh_adjust([0.02, 0.02, 0.02])
        self.assertEqual((h, b), ([0.06, 0.06, 0.06], [0.02, 0.02, 0.02]))

    def test_exact_tests(self):
        self.assertAlmostEqual(mca.binom_most_likely_two_sided(9, 10, 0.5), 0.021484375)
        self.assertAlmostEqual(mca.binom_most_likely_two_sided(8, 10, 0.5), 0.109375)
        self.assertAlmostEqual(mca.sign_two_sided(8, 10), 0.109375)
        self.assertAlmostEqual(mca.mcnemar_exact(17, 0), 2 / 2 ** 17)
        self.assertAlmostEqual(mca.mcnemar_exact(10, 1), 0.01171875)
        self.assertAlmostEqual(mca.mcnemar_exact(7, 1), 0.0703125)
        self.assertAlmostEqual(mca.mcnemar_exact(5, 0), 0.0625)
        self.assertAlmostEqual(mca.binom_tail_one_sided(5, 25, 0.05), 0.0071650157, places=6)
        self.assertAlmostEqual(mca.binom_tail_one_sided(4, 24, 0.05), 0.029782497, places=6)

    def test_family_sizes_and_membership(self):
        self.assertEqual({k: v['m'] for k, v in self.fam.items()},
                         {'primary': 15, 'calibration': 4, 'gate_permutation': 4,
                          'reader_categories': 16, 'all_quoted': 39})
        ids = [t['id'] for t in self.res['tests']]
        self.assertEqual(len(ids), len(set(ids)))
        for name in ('calibration', 'gate_permutation', 'reader_categories'):
            self.assertEqual(len(self.fam[name]['rows']), self.fam[name]['m'])

    def test_recomputed_p_matches_stored_values_within_rounding(self):
        for t in self.res['tests']:
            d = t['detail']
            if 'reported_p' in d:
                # stored summaries round to 4-6 decimals; recomputed p is exact
                self.assertLessEqual(abs(t['p'] - d['reported_p']), 0.00051, t['id'])
            if 'p_floor' in d:
                self.assertEqual(t['p'], d['p_floor'])
        # exact values quoted in the paper
        self.assertAlmostEqual(self.by_id['citation_chosen_binomial']['p'], 8.974445423077195e-139)
        self.assertAlmostEqual(self.by_id['citation_first_half_binomial']['p'], 6.969600897766336e-24)
        self.assertAlmostEqual(self.by_id['scale_spearman']['p'], 0.0212363173, places=8)
        self.assertAlmostEqual(self.by_id['scale_fisher']['p'], 0.0201341614, places=8)

    def test_primary_family_decisions(self):
        p = self.fam['primary']
        self.assertEqual(p['holm_rejected'],
                         ['citation_chosen_binomial', 'citation_first_half_binomial',
                          'gate_mcnemar_proxy_blind60'])
        self.assertEqual(p['bh_rejected'],
                         ['block_sign_5ms', 'citation_chosen_binomial',
                          'citation_first_half_binomial', 'gate_mcnemar_judge_blind60',
                          'gate_mcnemar_proxy_blind60', 'scale_fisher', 'scale_spearman'])
        rows = {r['id']: r for r in p['rows']}
        self.assertAlmostEqual(rows['citation_chosen_binomial']['holm'], 15 * 8.974445423077195e-139)
        self.assertAlmostEqual(rows['gate_mcnemar_proxy_blind60']['holm'],
                               13 * 2 / 2 ** 17, places=12)
        self.assertFalse(rows['reliance_pooled_mcnemar']['significant_holm'])
        self.assertTrue(rows['gate_mcnemar_judge_blind60']['significant_bh'])

    def test_all_quoted_family_decisions(self):
        a = self.fam['all_quoted']
        self.assertEqual(a['holm_rejected'],
                         ['citation_chosen_binomial', 'citation_first_half_binomial',
                          'gate_mcnemar_proxy_blind60', 'gate_permutation_blind60_acc',
                          'gate_permutation_blind60_kappa', 'gate_permutation_taskb27_acc',
                          'gate_permutation_taskb27_kappa'])
        self.assertEqual(a['bh_rejected'],
                         sorted(a['holm_rejected'] + ['calibration_5ms_p5']))
        rows = {r['id']: r for r in a['rows']}
        # in the all-quoted family the scale tests do not survive BH or Holm
        self.assertGreater(rows['scale_spearman']['bh'], 0.05)
        self.assertGreater(rows['scale_spearman']['holm'], 0.05)
        self.assertAlmostEqual(rows['scale_spearman']['bh'], 39 / 12 * 0.021484375, places=6)

    def test_tex_output_matches_paper(self):
        with tempfile.TemporaryDirectory() as tmp:
            main, allt = Path(tmp) / 'main.tex', Path(tmp) / 'all.tex'
            mca.write_tex(self.res, main, allt)
            self.assertEqual(main.read_text(), (PAPER / 'multiple-comparison-main.tex').read_text())
            self.assertEqual(allt.read_text(), (PAPER / 'multiple-comparison-all.tex').read_text())
            self.assertIn('Citation: chosen run (252/260 vs.\\ 25\\%)', main.read_text())
            self.assertIn('Gate permutation, blind 60 (acc)', allt.read_text())

    def test_saved_summary_matches(self):
        saved = json.loads((EVAL / 'results/multiple-comparison/summary.json').read_text())
        self.assertEqual(saved, self.res)
        self.assertEqual(len(saved['tests']), 39)


if __name__ == '__main__':
    unittest.main()
