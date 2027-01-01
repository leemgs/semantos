"""Checks for the cited-subset class x misstatement and triage-screen analyses.

Pins the headline numbers the abstract quotes (0/41 sufficient, 28/41 vs 4/36,
41/77 flagged, 28/32 misstatements captured) and the deterministic baselines
(flag-all, random at the same flag rate, flags per caught misstatement) and
the expanded-set consistency check on the 21 blind-extracted unlisted
statements.  No label, call or observation is created here.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EVAL = ROOT / 'code/evaluation'
sys.path.insert(0, str(EVAL))

import cited_subset_misstatement as csm  # noqa: E402
import cited_subset_triage as cst  # noqa: E402

SUMMARY = EVAL / 'results' / 'model-audit-summary'


class CitedSubsetMisstatementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = csm.evaluate()
        cls.committed = json.loads(
            (SUMMARY / 'cited-subset-misstatement.json').read_text())

    def test_evaluate_matches_committed_json(self):
        self.assertEqual(self.s, self.committed)

    def test_cross_vs_non_cross_verified(self):
        v = self.s['by_labeling_and_class']['verified']
        self.assertEqual(v['cross']['misstated'], 28)
        self.assertEqual(v['cross']['n'], 41)
        self.assertEqual(v['non_cross']['misstated'], 4)
        self.assertEqual(v['non_cross']['n'], 36)
        g = self.s['verified_cross_vs_non_cross']
        self.assertEqual(g['odds_ratio'], 17.23)
        self.assertAlmostEqual(g['fisher_two_sided_p'], 2.5367e-7, places=10)
        self.assertEqual(g['model_cluster_bootstrap95'], [0.2701, 0.8286])


class CitedSubsetTriageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = cst.evaluate()
        cls.committed = json.loads(
            (SUMMARY / 'cited-subset-triage.json').read_text())

    def test_evaluate_matches_committed_json(self):
        self.assertEqual(self.s, self.committed)

    def test_verified_screen_operating_point(self):
        v = self.s['triage_by_labeling']['verified']
        self.assertEqual((v['tp'], v['fp'], v['fn'], v['tn']), (28, 13, 4, 32))
        self.assertEqual(v['flagged'], 41)
        self.assertEqual(v['n'], 77)
        self.assertEqual(v['sensitivity'], 0.875)
        self.assertEqual(v['specificity'], 0.7111)
        self.assertEqual(v['npv'], 0.8889)
        self.assertEqual(self.s['triage_by_labeling']['blind_majority']
                         ['sensitivity'], 0.8519)

    def test_trivial_baselines(self):
        b = self.s['trivial_baselines_verified']
        self.assertEqual(b['flag_all']['sensitivity'], 1.0)
        self.assertEqual(b['flag_all']['specificity'], 0.0)
        self.assertEqual(b['random_at_same_flag_rate']['expected_tp'], 17.04)
        self.assertEqual(b['burden']['flagged_per_caught_misstatement'], 1.464)
        self.assertEqual(
            b['burden']['flagged_per_caught_if_all_checked'], 2.406)

    def test_expanded_extra21_consistency(self):
        e = self.s['expanded_extra21']
        x = e['extra21_screen']
        self.assertEqual((x['tp'], x['fp'], x['fn'], x['tn']), (6, 9, 0, 6))
        self.assertEqual(x['sensitivity'], 1.0)
        self.assertEqual(x['specificity'], 0.4)
        self.assertEqual(e['extra21_verdicts'], {'overstated': 6,
                                                  'supported': 15})
        c = e['combined_with_77_verified']
        self.assertEqual((c['tp'], c['fp'], c['fn'], c['tn']), (34, 22, 4, 38))
        self.assertEqual(c['n'], 98)
        self.assertEqual(c['sensitivity'], 0.8947)
        self.assertEqual(c['specificity'], 0.6333)


if __name__ == '__main__':
    unittest.main()
