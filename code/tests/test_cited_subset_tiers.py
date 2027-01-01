"""Checks for the within-cross tiering of the triage screen.

Pins the numbers the abstract and Section 5.2 quote (tier 1 quantified
rankings 21/21 misstated against 7/20 other comparisons and 4/36 non-cross;
21 flags catch 21/32 at 1.00 flag per catch with no false flags), the
operating points, the workload--catch curve, the rule/class variants and
the consistency check on the 21 unlisted statements.  No label, call or
observation is created here.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EVAL = ROOT / 'code/evaluation'
sys.path.insert(0, str(EVAL))

import cited_subset_tiers as cstg  # noqa: E402

SUMMARY = EVAL / 'results' / 'model-audit-summary'


class CitedSubsetTiersTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = cstg.evaluate()
        cls.committed = json.loads(
            (SUMMARY / 'cited-subset-tiers.json').read_text())

    def test_evaluate_matches_committed_json(self):
        self.assertEqual(self.s, self.committed)

    def test_tier_sizes_and_verified_rates(self):
        self.assertEqual(self.s['tier_sizes'],
                         {'tier1': 21, 'tier2': 20, 'tier3': 36})
        v = self.s['by_labeling']['verified']
        self.assertEqual((v['tier1']['misstated'], v['tier1']['n']), (21, 21))
        self.assertEqual((v['tier2']['misstated'], v['tier2']['n']), (7, 20))
        self.assertEqual((v['tier3']['misstated'], v['tier3']['n']), (4, 36))
        self.assertEqual(v['tier1']['rate_cp95'], [0.8389, 1.0])
        self.assertEqual(v['tier2']['rate_cp95'], [0.1539, 0.5922])
        self.assertEqual(v['tier3']['rate_cp95'], [0.0311, 0.2606])
        self.assertEqual(self.s['verdicts_by_tier_verified']['tier1'],
                         {'overstated': 17, 'wrong': 4})

    def test_labeling_robustness(self):
        b = self.s['by_labeling']
        self.assertEqual(b['blind_majority']['tier1']['misstated'], 16)
        self.assertEqual(b['blind_majority']['tier2']['misstated'], 7)
        self.assertEqual(b['blind_majority']['tier3']['misstated'], 4)
        self.assertEqual(b['strictest']['tier1']['misstated'], 4)
        self.assertEqual(b['strictest']['tier2']['misstated'], 7)

    def test_operating_points(self):
        o = self.s['operating_points_verified']
        t1 = o['tier1_only']
        self.assertEqual((t1['tp'], t1['fp'], t1['fn'], t1['tn']),
                         (21, 0, 11, 45))
        self.assertEqual((t1['sensitivity'], t1['ppv'], t1['specificity'],
                          t1['flags_per_catch']), (0.6562, 1.0, 1.0, 1.0))
        self.assertEqual(t1['sensitivity_cp95'], [0.4681, 0.8143])
        t12 = o['tier1_tier2']
        self.assertEqual((t12['tp'], t12['fp'], t12['fn'], t12['tn']),
                         (28, 13, 4, 32))
        self.assertEqual((t12['flags_per_catch'], t12['random_expected_caught']),
                         (1.464, 17.04))
        self.assertEqual(o['all']['flags_per_catch'], 2.406)

    def test_workload_catch_curve(self):
        c = self.s['workload_catch_curve']
        self.assertEqual(c['points'], [[0, 0], [21, 21], [41, 28], [77, 32]])
        self.assertEqual(c['normalized_area'], 0.7332)
        self.assertEqual(c['random_normalized_area'], 0.5)

    def test_between_tier_tests(self):
        t = self.s['between_tier_tests']
        self.assertEqual(t['fisher_tier1_vs_tier2'], 4.4e-06)
        self.assertEqual(t['fisher_tier2_vs_tier3'], 0.0415)
        self.assertEqual(t['cochran_armitage_trend']['z'], 6.411)
        self.assertEqual(t['cochran_armitage_trend']['p_two_sided'], 1.447e-10)

    def test_cluster_checks(self):
        b = self.s['model_cluster_bootstrap95']
        self.assertEqual(b['tier1_rate'], [1.0, 1.0])
        self.assertEqual(b['tier1_sensitivity'], [0.4375, 0.8889])
        self.assertEqual(
            self.s['leave_one_model_out']['tier1_sensitivity_min_max'],
            [0.5769, 0.7273])
        per = self.s['per_model']
        self.assertEqual(
            sum(1 for m in per.values() if m['tier1'] > 0), 8)

    def test_rule_variants(self):
        r = self.s['rule_variants_verified']
        self.assertEqual((r['base_rank_and_quant']['n_flagged'],
                          r['base_rank_and_quant']['misstated']), (21, 21))
        self.assertEqual((r['wide_quantifiers_include_all_across']
                          ['n_flagged'],
                          r['wide_quantifiers_include_all_across']
                          ['misstated']), (23, 21))
        self.assertEqual(r['wide_quantifiers_include_all_across']['ppv'],
                         0.913)
        self.assertEqual((r['without_significantly']['n_flagged'],
                          r['without_significantly']['misstated']), (20, 20))
        self.assertEqual((r['quantifier_only']['n_flagged'],
                          r['quantifier_only']['misstated']), (22, 21))
        self.assertEqual((r['comparative_predicate_only']['n_flagged'],
                          r['comparative_predicate_only']['misstated']),
                         (30, 23))
        self.assertEqual((r['named_rival_config_only']['n_flagged'],
                          r['named_rival_config_only']['misstated']),
                         (34, 22))

    def test_class_variants_all_zero_sufficient(self):
        c = self.s['class_variants']
        self.assertEqual(c['base_cross_all41']['sufficient'], 0)
        self.assertEqual(c['base_cross_all41']['n'], 41)
        self.assertEqual(c['comparative_predicate_only']['misstated'], 23)
        self.assertEqual(c['rival_value_only']['misstated'], 5)
        self.assertEqual(c['quantified_ranking_tier1']['misstated'], 21)
        self.assertEqual(c['named_rival_config_only']['misstated'], 22)
        self.assertEqual(c['non_cross_reference']['misstated'], 4)
        for name in ('base_cross_all41', 'comparative_predicate_only',
                     'rival_value_only', 'quantified_ranking_tier1',
                     'named_rival_config_only'):
            self.assertEqual(c[name]['sufficient'], 0, name)

    def test_expanded_extra21(self):
        e = self.s['expanded_extra21']
        self.assertEqual((e['tier1']['n'], e['tier1']['overstated'],
                          e['tier1']['supported']), (9, 6, 3))
        self.assertEqual((e['tier2']['n'], e['tier2']['overstated']),
                         (12, 0))
        p = e['pooled_with_77_verified']['tier1']
        self.assertEqual((p['n'], p['misstated_or_overstated']), (30, 27))
        self.assertEqual(p['ppv'], 0.9)


if __name__ == '__main__':
    unittest.main()
