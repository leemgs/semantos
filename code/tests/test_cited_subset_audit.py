"""Checks for the R6 citation-budget / exact-inference / robustness audit
(Appendix AD).

Pins the numbers the body sentence and Appendix AD quote: the citation-cap
frontier (a four-ID cap suffices for 41/41), the required-vs-observed rival
share (94 of 240 slots against 4), the random-allocation baseline (21.58/41
expected sufficient), the exact permutation p values, the tie-breaking
bounds, the minimum label-flip distances and the definition-free value-error
operating point. No label, call or observation is created here.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EVAL = ROOT / 'code/evaluation'
sys.path.insert(0, str(EVAL))

import cited_subset_audit as csa  # noqa: E402

SUMMARY = EVAL / 'results' / 'model-audit-summary'
PAPER = ROOT / 'paper'


class CitedSubsetAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = csa.evaluate()
        cls.committed = json.loads(
            (SUMMARY / 'cited-subset-audit.json').read_text())
        cls.b = cls.s['budget_frontier']
        cls.e = cls.s['exact_permutation_inference']
        cls.t = cls.s['tiebreak_bounds']['orderings']
        cls.f = cls.s['label_flip_perturbation']
        cls.d = cls.s['dual_endpoint_operating_points']

    def test_evaluate_matches_committed_json(self):
        self.assertEqual(self.s, self.committed)

    def test_budget_frontier(self):
        b = self.b
        self.assertEqual(b['n_cross_claims'], 41)
        self.assertEqual(b['cap'], 6)
        self.assertEqual(b['cap_feasibility'],
                         {'2': 11, '3': 16, '4': 41, '5': 41, '6': 41})
        self.assertEqual(b['cap_feasibility_share'],
                         {'2': 0.2683, '3': 0.3902, '4': 1.0,
                          '5': 1.0, '6': 1.0})
        self.assertEqual(b['minimal_sufficient_set_size_dist'],
                         {'2': 11, '3': 5, '4': 25})
        self.assertEqual(b['required_swaps_dist'],
                         {'1': 11, '2': 7, '3': 23})
        self.assertEqual(b['required_swaps_total'], 94)
        self.assertEqual(b['required_swaps_mean'], 2.2927)
        self.assertEqual((b['cited_id_slots_min'], b['cited_id_slots_max']),
                         (234, 240))
        self.assertEqual(b['required_rival_share_of_cited_slots'],
                         [0.3917, 0.4017])
        self.assertEqual(b['observed_rival_run_citations'], 4)
        self.assertEqual(b['observed_rival_share_of_cited_slots'],
                         [0.0167, 0.0171])
        self.assertEqual(b['rival_share_shortfall_factor'], 23.5)
        self.assertEqual(b['coverage_definition_sensitivity'],
                         {'n': 41, 'any_rival_run_cited': 2,
                          'at_least_half_of_compared_rivals_cited': 0,
                          'all_compared_rivals_cited': 0})
        r = b['random_allocation_baseline']
        self.assertEqual(r['p_sufficient_by_minimal_set_size'],
                         {'2': 0.7007, '3': 0.5662, '4': 0.4416})
        self.assertEqual(r['expected_sufficient_claims'], 21.58)
        self.assertEqual(r['expected_sufficient_share'], 0.5263)
        self.assertEqual(r['observed_sufficient_claims'], 0)

    def test_exact_permutation_inference(self):
        e = self.e
        self.assertEqual(e['hypergeometric_state_space'], 417)
        self.assertEqual(e['hypergeom_p_tier1_all21'], 3.228e-11)
        self.assertEqual(e['hypergeom_p_observed_state'], 9.9e-13)
        self.assertEqual(e['ca_statistic_observed'], 81)
        self.assertEqual(e['ca_statistic_null_mean'], 57.7662)
        self.assertEqual(e['ca_exact_p_two_sided'], 1.317e-11)
        self.assertEqual(e['ca_exact_p_one_sided'], 1.309e-11)
        self.assertEqual(e['ca_asymptotic_z'], 6.411)
        self.assertEqual(e['ca_asymptotic_p_two_sided'], 1.447e-10)
        self.assertEqual(e['area_observed'], 0.7332)
        self.assertEqual(e['area_null_mean'], 0.5065)
        self.assertEqual(e['area_exact_p_ge_observed'], 1.492e-11)
        fam = e['tier_test_family']
        self.assertEqual(fam['m'], 6)
        self.assertEqual(len(fam['tests']), 6)
        self.assertEqual(len(fam['holm_reject']), 6)
        self.assertEqual(len(fam['bh_reject']), 6)
        self.assertEqual(fam['tests']['fisher_tier1_vs_rest'], 3.228e-11)
        self.assertEqual(fam['holm_adjusted']['fisher_tier2_vs_tier3'],
                         0.0415)

    def test_tiebreak_bounds(self):
        t = self.t
        self.assertEqual(
            (t['tier_order']['expected_caught_at_21'],
             t['tier_order']['worst_caught_at_21'],
             t['tier_order']['best_caught_at_21']), (21.0, 21, 21))
        self.assertEqual(
            (t['tier_order']['expected_area'], t['tier_order']['worst_area'],
             t['tier_order']['best_area']), (0.7332, 0.6887, 0.7776))
        self.assertEqual(
            (t['rank_and_quant']['worst_caught_at_21'],
             t['rank_and_quant']['best_caught_at_21']), (21, 21))
        self.assertEqual(
            (t['quant_only']['expected_caught_at_21'],
             t['quant_only']['worst_caught_at_21'],
             t['quant_only']['best_caught_at_21']), (20.05, 20, 21))
        self.assertEqual(t['cross_class']['worst_caught_at_21'], 8)
        self.assertEqual(t['rank_only']['worst_caught_at_21'], 5)
        self.assertEqual(
            (t['word_count']['expected_caught_at_21'],
             t['word_count']['worst_caught_at_21'],
             t['word_count']['best_caught_at_21']), (9.33, 8, 12))
        self.assertEqual(
            (t['char_count']['worst_caught_at_21'],
             t['char_count']['best_caught_at_21']), (9, 9))
        self.assertEqual(
            (t['numeric_tokens']['worst_caught_at_21'],
             t['numeric_tokens']['best_caught_at_21']), (1, 8))
        self.assertEqual(
            (t['random_order']['worst_caught_at_21'],
             t['random_order']['best_caught_at_21']), (0, 21))

    def test_label_flip_perturbation(self):
        f = self.f
        env = f['single_flip_envelope']
        self.assertEqual(env['fisher_tier1_vs_tier2_max'], 5.059e-05)
        self.assertEqual(env['trend_exact_two_sided_max'], 1.774e-10)
        self.assertEqual(env['area_normalized_min'], 0.7182)
        self.assertEqual(env['area_normalized_max'], 0.7491)
        self.assertTrue(env['all_single_flips_keep_area_above_0.6983'])
        self.assertEqual(len(f['single_flip_types']), 5)
        m = f['min_flips_to_boundary']
        self.assertEqual(m['area_below_second_best_0.6983']['min_flips'], 3)
        self.assertEqual(m['fisher_tier1_vs_tier2_p_gt_0.05']['min_flips'], 7)
        self.assertEqual(m['tier1_rate_le_tier2_rate']['min_flips'], 13)
        self.assertEqual(m['trend_exact_p_gt_0.05']['min_flips'], 15)
        self.assertEqual(m['area_below_second_best_0.6983']['examples'],
                         [[21, 7, 7]])

    def test_dual_endpoint_operating_points(self):
        d = self.d
        self.assertEqual(d['n_claims'], 77)
        self.assertEqual(d['verdicts_by_tier'], {
            'tier1': {'overstated': 17, 'wrong': 4},
            'tier2': {'correct': 13, 'wrong': 7},
            'tier3': {'correct': 32, 'wrong': 2, 'wrong attribution': 1,
                      'wrong unit': 1}})
        ep = d['endpoints']
        self.assertEqual(ep['any_misstatement']['positives'], 32)
        self.assertEqual(ep['overstatement_only']['positives'], 17)
        self.assertEqual(ep['value_error_only']['positives'], 15)
        v1 = ep['value_error_only']['operating_points']['tier1_only']
        self.assertEqual((v1['tp'], v1['fp'], v1['fn'], v1['tn']),
                         (4, 17, 11, 45))
        self.assertEqual((v1['sensitivity'], v1['specificity'], v1['ppv'],
                          v1['npv']), (0.2667, 0.7258, 0.1905, 0.8036))
        self.assertEqual(v1['sensitivity_cp95'], [0.0779, 0.551])
        self.assertEqual(v1['ppv_cp95'], [0.0545, 0.4191])
        v12 = ep['value_error_only']['operating_points']['tier1_tier2']
        self.assertEqual((v12['tp'], v12['fp'], v12['fn'], v12['tn']),
                         (11, 30, 4, 32))
        self.assertEqual((v12['sensitivity'], v12['specificity'],
                          v12['ppv']), (0.7333, 0.5161, 0.2683))
        o1 = ep['overstatement_only']['operating_points']['tier1_only']
        self.assertEqual((o1['tp'], o1['fp'], o1['fn'], o1['tn']),
                         (17, 4, 0, 56))
        self.assertEqual((o1['sensitivity'], o1['specificity'], o1['ppv']),
                         (1.0, 0.9333, 0.8095))
        self.assertEqual(d['tier1_overstatement_cues'],
                         {'consistently': 7, 'across_all': 6,
                          'significantly': 4})
        self.assertEqual(d['tier1_wrong_value_claims'],
                         {'n': 4, 'models': ['DeepSeek-V3.2']})

    def test_paper_text_appendix_ad(self):
        body = (PAPER / '050-results.tex').read_text()
        app = (PAPER / '110-appendix.tex').read_text()
        self.assertIn('A four-ID cap already covers 41/41 claims', body)
        self.assertIn('a random six-ID draw would have been sufficient for '
                      '21.6/41', body)
        self.assertIn('definition-free value errors are caught 4/15 at '
                      'tier~1 and 11/15 at tiers 1--2', body)
        self.assertIn('Appendix~\\ref{app:budget}', body)
        for t in ('Citation-Budget Frontier, Exact Inference and '
                  'Robustness of the Triage Screen (Appendix AD)',
                  '\\label{app:budget}',
                  '\\label{tab:budget-frontier}',
                  '\\label{tab:tiebreak-bounds}',
                  '\\label{tab:dual-endpoint}',
                  '0.701 / 0.566 / 0.442',
                  '21.58 (52.6\\%) / 0 of 41',
                  '=3.2\\times10^{-11}$',
                  '$1.32\\times10^{-11}$',
                  '$1.49\\times10^{-11}$',
                  '0.7182--0.7491',
                  '4/15 (26.7\\%, CP 7.8--55.1)',
                  '19.0\\% (5.5--41.9)',
                  '11/15 (73.3\\%, 44.9--92.2)',
                  '``consistently\'\' 7, ``across all\'\' 6, '
                  '``significantly\'\' 4'):
            self.assertIn(t, app)


if __name__ == '__main__':
    unittest.main()
