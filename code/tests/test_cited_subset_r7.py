"""Checks for the R7 allocation / refutation-witness / cost-sensitive triage /
cross-validation audit (Appendix AE).

Pins the numbers the body clause and Appendix AE quote: the minimum
sufficient allocation (137 IDs; 96 rival IDs = 70.1%), the minimum-edit
theorem (94 edits, zero optimality gap on 41/41), the knapsack frontier
(41/100/137 IDs -> 17/31/41 claims), the in-prompt refutation witnesses
(21/21 present, 0/21 captured), the cost-sensitive break-evens (1, 20/7, 9;
value errors 41/11, 9; tier 1 never optimal there), the auto-pass risk
bounds and the leave-one-model/cue-family/class-out and SQLite leave-one-out
ranges.  No label, call or observation is created here.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EVAL = ROOT / 'code/evaluation'
sys.path.insert(0, str(EVAL))

import cited_subset_r7 as csr  # noqa: E402

SUMMARY = EVAL / 'results' / 'model-audit-summary'
PAPER = ROOT / 'paper'


class CitedSubsetR7Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = csr.evaluate()
        cls.committed = json.loads(
            (SUMMARY / 'cited-subset-r7.json').read_text())
        cls.a = cls.s['allocation_optimizer']
        cls.w = cls.s['refutation_witnesses']
        cls.c = cls.s['cost_sensitive_triage']
        cls.r = cls.s['robustness_crossval']

    def test_evaluate_matches_committed_json(self):
        self.assertEqual(self.s, self.committed)

    def test_allocation_optimizer(self):
        a = self.a
        m = a['minimum_sufficient_allocation']
        self.assertEqual(m['total_ids'], 137)
        self.assertEqual(m['mean_ids_per_claim'], 3.3415)
        self.assertEqual(m['size_dist'], {'2': 11, '3': 5, '4': 25})
        self.assertEqual(m['rival_ids'], 96)
        self.assertEqual(m['rival_share'], 0.7007)
        self.assertEqual(m['slots_saved_vs_observed_max'], 103)
        self.assertEqual(m['slots_saved_share_max'], 0.4292)
        t = a['minimum_edit_theorem']
        self.assertEqual(t['lower_bound_total'], 94)
        self.assertEqual(t['greedy_attained_total'], 94)
        self.assertEqual(t['optimality_gap_total'], 0)
        self.assertEqual(t['claims_with_zero_gap'], 41)
        k = a['knapsack_frontier']['budget_to_max_sufficient_claims']
        self.assertEqual(
            {b: v['max_sufficient_claims'] for b, v in k.items()},
            {'41': 17, '82': 27, '100': 31, '137': 41, '240': 41})
        self.assertEqual(k['100']['max_misstated_claims_sufficient'], 28)
        self.assertEqual(a['knapsack_frontier']['min_budget_all_41'], 137)
        rb = a['baselines']['random_six_id_draw']
        self.assertEqual(rb['p_a_given_rival_config_absent'], 0.1547)
        self.assertEqual(rb['expected_missing_rival_configs_total'], 14.85)
        self.assertEqual(rb['expected_sufficient_claims'], 21.58)
        self.assertEqual(rb['expected_witness_capture'], 6.13)
        sel = a['selectors']
        self.assertEqual(sel['observed_models']['sufficient_claims'], 0)
        self.assertEqual(sel['observed_models']['edits_to_sufficiency'], 94)
        self.assertEqual(sel['recency_first_six_retrieval_ids']
                         ['sufficient_claims'], 41)
        self.assertEqual(sel['recency_first_six_retrieval_ids']
                         ['witness_capture'], 0)
        self.assertEqual(sel['optimal_witness_aware_selector']['cited_ids'],
                         137)
        self.assertEqual(sel['optimal_witness_aware_selector']
                         ['witness_capture'], 21)

    def test_refutation_witnesses(self):
        w = self.w
        self.assertEqual(w['tier1_claims_checked'], 21)
        self.assertEqual(w['claims_with_in_prompt_witness'], 21)
        self.assertEqual(w['witness_kind_dist'],
                         {'chosen_lowest_paired_blocks': 19,
                          'threshold_above_800': 1,
                          'max_vs_min_183.217': 1})
        self.assertEqual(w['strongest_witness_id_dist'],
                         {'retrieval-3-8-s50000_aone': 20,
                          'retrieval-3-8-s1000000_aall': 1})
        self.assertEqual(
            w['primary_witness_occurrences_in_all_299_records'], 0)
        self.assertEqual(w['observed_witness_capture'],
                         {'claims_capturing_own_witness': 0,
                          'of_claims': 21,
                          'rival_run_citations_total': 4,
                          'rival_run_citations_that_refute': 0})
        self.assertEqual(w['prompt_runs']['witness_blocks_for_chosen_lowest'],
                         [6, 8])
        self.assertEqual(w['prompt_runs']['chosen_lowest_blocks'], 8)
        self.assertEqual(w['zero_extra_cost_witness_covering']['claims'], 21)
        self.assertEqual(
            w['zero_extra_cost_witness_covering']['min_total_ids_unchanged'],
            137)
        blocks = [x['block'] for x in w['observed_rival_citations']]
        self.assertEqual(sorted(set(blocks)), [4, 7])

    def test_cost_sensitive_triage(self):
        e = self.c['endpoints']
        self.assertEqual(e['any_misstatement']['optimal_regions'],
                         [{'r': '[0, 1]', 'policy': 'none'},
                          {'r': '[1, 20/7]', 'policy': 'tier1'},
                          {'r': '[20/7, 9]', 'policy': 'tier1_2'},
                          {'r': '[9, inf)', 'policy': 'all'}])
        self.assertEqual(e['overstatement_only']['optimal_regions'],
                         [{'r': '[0, 21/17]', 'policy': 'none'},
                          {'r': '[21/17, inf)', 'policy': 'tier1'}])
        self.assertEqual(e['value_error_only']['optimal_regions'],
                         [{'r': '[0, 41/11]', 'policy': 'none'},
                          {'r': '[41/11, 9]', 'policy': 'tier1_2'},
                          {'r': '[9, inf)', 'policy': 'all'}])
        v = e['value_error_only']['counts_by_cut']
        self.assertEqual(v['tier1'], {'tp': 4, 'fp': 17, 'fn': 11,
                                      'tn': 45, 'flagged': 21})
        self.assertEqual(v['tier1_2'], {'tp': 11, 'fp': 30, 'fn': 4,
                                        'tn': 32, 'flagged': 41})
        ar = e['any_misstatement']['auto_pass_selective_risk']
        self.assertEqual(ar['tier1']['risk'], 0.1964)
        self.assertEqual(ar['tier1']['cp95'], [0.1023, 0.3243])
        self.assertEqual(ar['tier1_2']['risk'], 0.1111)
        self.assertEqual(ar['tier1_2']['cp95'], [0.0311, 0.2606])
        self.assertEqual(ar['tier1_2']['one_sided_upper90'], 0.2099)
        self.assertEqual(ar['tier1_2']['one_sided_upper80'], 0.1797)
        my = e['any_misstatement']['marginal_yield_tier1_to_tier1_2']
        self.assertEqual((my['extra_true_positives'], my['extra_flags'],
                          my['yield'], my['cp95']),
                         (7, 20, 0.35, [0.1539, 0.5922]))
        ow = self.c['ordering_workload']
        self.assertEqual(
            (ow['review_budget_to_catch_21_of_32']['tier_order'],
             ow['review_budget_to_catch_21_of_32']['random_order'],
             ow['review_budget_to_catch_21_of_32']['word_count'],
             ow['review_budget_to_catch_28_of_32']['tier_order'],
             ow['review_budget_to_catch_28_of_32']['random_order']),
            (21, 51, 39, 41, 68))

    def test_robustness_crossval(self):
        r = self.r
        s = r['lomo_summary']
        self.assertEqual(s['n_folds'], 10)
        self.assertEqual(s['tier1_all_misstated_folds'], 10)
        self.assertEqual(s['fisher_tier1_vs_tier2_max_p'], 0.0008157)
        self.assertEqual(s['trend_exact_max_p'], 1.769e-08)
        self.assertEqual(s['area_range'], [0.7044, 0.7524])
        self.assertEqual(s['missing_rival_configs_range'], [65, 91])
        self.assertEqual(s['rival_run_citations_values'], [0, 4])
        self.assertEqual(s['value_error_tier1_sensitivity_range'], [0.0, 0.4])
        lo = r['lofo_summary']
        self.assertEqual((lo['n_folds'], lo['tier1_all_misstated_folds'],
                          lo['fisher_tier1_vs_tier2_max_p'],
                          lo['trend_exact_max_p'], lo['area_range']),
                         (3, 3, 0.0004376, 9.83e-08, [0.7337, 0.7365]))
        lc = r['loco_summary']
        self.assertEqual((lc['n_folds'], lc['tier1_all_misstated_folds'],
                          lc['fisher_tier1_vs_tier2_max_p'],
                          lc['trend_exact_max_p']),
                         (3, 3, 4.4e-06, 4.4e-06))
        sq = r['sqlite_leave_one_out']
        self.assertEqual((sq['sensitivity_range'], sq['specificity_range'],
                          sq['ppv_range']),
                         ([0.9167, 1.0], [0.8462, 0.9231],
                          [0.8462, 0.9231]))

    def test_paper_text_appendix_ae(self):
        body = (PAPER / '050-results.tex').read_text()
        app = (PAPER / '110-appendix.tex').read_text()
        guide = (PAPER / 'appendix_moved/guide.tex').read_text()
        moved = (PAPER / 'appendix_moved/appendix_moved.tex').read_text()
        self.assertIn('a minimum sufficient list uses 137 of 240 cited IDs '
                      'and 0/21 universal claims cite the in-prompt '
                      'counterexample run', body)
        self.assertIn('Appendix~\\ref{app:r7}', body)
        for t in ('Optimal Citation Allocation, Refutation Witnesses, '
                  'Cost-Sensitive Triage and Cross-Validation (Appendix AE)',
                  '\\label{app:r7}',
                  '\\label{tab:r7-allocation}',
                  '\\label{tab:r7-witness}',
                  '\\label{tab:r7-cost}',
                  '\\label{tab:r7-robust}',
                  '137', '70.1\\%', '94', '21/21', '0/21',
                  'retrieval-3-8-s50000\\_aone',
                  'retrieval-3-8-s1000000\\_aall',
                  '20/7', '41/11', '0.7044--0.7524'):
            self.assertIn(t, app)
        self.assertIn('Tables~1--112 and V.1--V.2', guide)
        self.assertIn('AE & Optimal Citation Allocation', guide)
        self.assertIn('Tables~1--112 and V.1--V.2', moved)
        self.assertIn('Xing et al.\\ evaluate explanation attribution via '
                      'citation masking and recovery', (
                          PAPER / '015-background_related.tex').read_text())


if __name__ == '__main__':
    unittest.main()
