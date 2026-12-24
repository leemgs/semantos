"""Checks for the disagreement decomposition audit (disagreement_audit.py).

Every number is recomputed from the released label sheets (no new label or
call): the 97-claim blind panel (author-verified labels plus three blind
non-author annotators) and the SQLite Task B dual reading (n=27).
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT / 'paper'
EVAL = ROOT / 'code/evaluation'
sys.path.insert(0, str(EVAL))

import disagreement_audit as da  # noqa: E402


class DisagreementAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = da.evaluate(EVAL / 'results', PAPER)
        cls.panel = cls.res['panel_97']
        cls.taskb = cls.res['taskb_27']

    def test_agreement_statistics(self):
        # exact two-sided McNemar: 5 vs 0 = 2/2^5; 7 vs 2 = 0.1796875
        self.assertAlmostEqual(da.mcnemar_exact(5, 0), 0.0625)
        self.assertAlmostEqual(da.mcnemar_exact(7, 2), 0.1796875)
        self.assertAlmostEqual(da.mcnemar_exact(0, 0), 1.0)
        a = [0, 0, 1, 1]
        b = [0, 1, 1, 1]
        self.assertAlmostEqual(da.pabak(a, b), 0.5)
        self.assertAlmostEqual(da.cohen_kappa(a, b)[1], 0.5)
        self.assertAlmostEqual(da.gwet_ac1_binary(a, b), (0.75 - 2 * 0.625 * 0.375) /
                              (1 - 2 * 0.625 * 0.375))
        pos, neg = da.positive_negative_agreement([1, 1, 0, 0], [1, 0, 0, 0])
        self.assertAlmostEqual(pos, 2 / 3)
        self.assertAlmostEqual(neg, 2 * 2 / 5)

    def test_panel_counts_and_classification(self):
        p = self.panel
        self.assertEqual(p['verified_misstated_count'], 41)
        self.assertEqual(p['majority_of_three']['misstated_count'], 36)
        self.assertEqual(p['majority_of_three']['agreement_with_verified_count'], 92)
        self.assertTrue(p['majority_of_three']['differences_are_scope_items'])
        self.assertEqual([x['id'] for x in p['majority_of_three']['differences']],
                         [58, 63, 69, 73, 77])
        self.assertAlmostEqual(p['majority_of_three']['mcnemar_vs_verified']['exact_p'], 0.0625)
        self.assertEqual(p['disagreement_total'], 21)
        got = {k: v['pairs'] for k, v in p['disagreement_classification'].items()}
        self.assertEqual(got, {'scope_parenthetical': 10, 'part_whole_boundary': 4,
                               'significance_strictness': 3, 'range_basis': 2,
                               'stale_sheet_row': 2})
        self.assertEqual(p['unanimous_four_raters'], 82)
        self.assertEqual(p['items_with_any_disagreement'], 15)
        self.assertEqual(p['disagreement_count'],
                         {'annotator1': 5, 'annotator2': 9, 'annotator3': 7})

    def test_panel_agreement_and_sensitivity(self):
        a1 = self.panel['annotators']['annotator1']['all']
        a2 = self.panel['annotators']['annotator2']['all']
        a3 = self.panel['annotators']['annotator3']['all']
        self.assertAlmostEqual(a1['kappa_7'], 0.918, places=3)
        self.assertAlmostEqual(a1['kappa_binary'], 0.9144, places=4)
        self.assertAlmostEqual(a2['kappa_7'], 0.8558, places=4)
        self.assertAlmostEqual(a2['kappa_binary'], 0.808, places=3)
        self.assertAlmostEqual(a3['kappa_7'], 0.885, places=3)
        self.assertAlmostEqual(a3['kappa_binary'], 0.8707, places=4)
        self.assertAlmostEqual(a2['pabak'], 0.8144, places=4)
        self.assertAlmostEqual(a2['gwet_ac1'], 0.8206, places=4)
        e2 = self.panel['annotators']['annotator2']['excl_stale_sheet_rows']
        e3 = self.panel['annotators']['annotator2']['excl_stale_and_scope']
        f3 = self.panel['annotators']['annotator3']['excl_stale_and_scope']
        self.assertEqual(e2['n'], 95)
        self.assertAlmostEqual(e2['kappa_binary'], 0.8476, places=4)
        self.assertEqual(e3['n'], 90)
        self.assertAlmostEqual(e3['kappa_binary'], 0.9537, places=4)
        self.assertAlmostEqual(f3['kappa_binary'], 0.9767, places=4)
        self.assertAlmostEqual(self.panel['annotators']['annotator1']['excl_stale_and_scope']['kappa_binary'],
                               0.9057, places=4)

    def test_taskb_two_readings(self):
        t = self.taskb
        self.assertEqual(t['n'], 27)
        self.assertEqual(t['first_yes'], 14)
        self.assertEqual(t['second_yes'], 19)
        self.assertEqual(t['confusion'], {'both_yes': 12, 'first_no_second_yes': 7,
                                          'first_yes_second_no': 2, 'both_no': 6})
        self.assertEqual(t['agree_count'], 18)
        self.assertAlmostEqual(t['kappa'], 0.3231, places=3)
        self.assertAlmostEqual(t['pabak'], 0.3333, places=3)
        self.assertAlmostEqual(t['gwet_ac1'], 0.3648, places=3)
        self.assertAlmostEqual(t['positive_agreement'], 0.7273, places=3)
        self.assertAlmostEqual(t['negative_agreement'], 0.5714, places=3)
        self.assertAlmostEqual(t['mcnemar_marginal']['exact_p'], 0.1797, places=3)
        comp = t['by_completeness']
        self.assertEqual((comp['complete']['n'], comp['incomplete']['n']), (12, 15))
        self.assertAlmostEqual(comp['complete']['agreement'], 0.6667, places=3)
        self.assertAlmostEqual(comp['incomplete']['agreement'], 0.6667, places=3)
        self.assertEqual(t['distinct_texts'], {'n': 23, 'agree_count': 16,
                                               'agreement': 0.6957, 'kappa': 0.3207})
        self.assertEqual(len(t['duplicate_groups']), 2)
        self.assertTrue(all(not g['second_consistent'] for g in t['duplicate_groups']))
        self.assertTrue(all(g['first_consistent'] for g in t['duplicate_groups']))
        self.assertEqual(t['disagreement_error_types_first_no_second_yes'],
                         {'superlative_or_comparison': 2, 'wrong_value': 2,
                          'quantifier_or_frequency': 2, 'range_or_extremum': 1})

    def test_tex_tables_render(self):
        panel = da.tex_panel(self.res)
        taskb = da.tex_taskb(self.res)
        self.assertIn('Decomposition of the 21 pairwise disagreements', panel)
        self.assertIn('36/97 = 37.1', panel)
        self.assertIn('0.954', panel)
        self.assertIn('18/27 = 66.7', taskb)
        self.assertIn('0.33 / 0.36', taskb)
        self.assertIn('2 of 2 / 0 of 2', taskb)


if __name__ == '__main__':
    unittest.main()
