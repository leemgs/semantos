"""Checks for the controlled success-boundary contrast (success_contrast.py).

Every count is recomputed from the committed runs and saved answers; the
LaTeX table in paper/success-contrast.tex must equal the regenerated output.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT/'paper'
EVAL = ROOT/'code/evaluation'
sys.path.insert(0, str(EVAL))

import success_contrast as sc  # noqa: E402


class SuccessContrastTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = sc.analyse(EVAL/'results')

    def test_kernel_main_contrast(self):
        km = self.out['kernel_main']
        self.assertEqual((km['heldout']['periods']['5ms']['block_wins'].get(sc.CONTROL),
                          km['heldout']['periods']['8ms']['block_wins'].get(sc.CONTROL)), (9, 8))
        self.assertEqual(km['heldout']['control_best_blocks'], [17, 20])
        ne = km['no_evidence_llm']
        self.assertEqual((ne['n'], ne['optimal']), (50, 6))
        self.assertEqual(ne['choices'], {'s50000_aone': 31, 's1000000_aone': 13, 's50000_aall': 6})
        self.assertEqual((ne['mean_p95_us']['5ms'], ne['mean_p95_us']['8ms']), (501.0, 531.6))
        r = km['restricted_selector_1block']
        self.assertEqual((r['windows'], r['optimal_windows'], r['wrong_windows'], r['wrong_choice']),
                         (10, 6, 4, 's50000_aone'))
        self.assertEqual(r['wrong_paired_pct'], {'5ms': [145.0, 125.2], '8ms': [179.8, 155.6]})
        self.assertEqual(km['full_table_selector']['choice'], 's50000_aall')
        lf = km['llm_full']
        self.assertEqual((lf['n'], lf['optimal'], lf['one_sided'], lf['retrieval_citations'],
                          lf['retrieval_chosen'], lf['claims'], lf['misstated']),
                         (50, 45, 46, 260, 252, 77, 32))

    def test_sqlite_contrast(self):
        sq = self.out['sqlite']
        self.assertEqual(sq['heldout']['best'], 'sync_off_wal')
        self.assertEqual(sq['heldout']['block_winners'], {'sync_off_wal': 7, 'sync_normal_wal': 3})
        d = sq['default_rule_delete']
        self.assertEqual(d['choice'], 'sync_off_delete')
        self.assertEqual(d['heldout_pct_vs_best'], [200.2, 61.4])
        self.assertTrue(d['positive_ci_excludes_zero'])
        dp = sq['default_preserving_config']
        self.assertEqual((dp['choice'], dp['heldout_pct_vs_best']), ('sync_normal_delete', [3922.8, 499.8]))
        r = sq['restricted_selector_1block']
        self.assertEqual((r['windows'], r['optimal_windows'], r['wrong_windows'], r['wrong_choice']),
                         (10, 8, 2, 'sync_normal_wal'))
        self.assertEqual(sq['runs_only_selector']['choice'], 'sync_normal_wal')
        self.assertEqual(sq['runs_only_selector']['heldout_pct_vs_best'], [20.6, 26.7])
        jf = sq['llm_json_full']
        self.assertEqual((jf['n'], jf['choices'], jf['one_sided']),
                         (27, {'sync_normal_wal': 21, 'sync_off_wal': 6}, 23))
        self.assertEqual(jf['author_read_run_misstated'], [13, 21])
        tf = sq['llm_text']['text_full']
        self.assertEqual((tf['n'], tf['choices'], tf['one_sided_answers'], tf['cited_chosen'],
                          tf['cited_runs'], tf['overstated_proxy'], tf['cites_doc']),
                         (28, {'sync_off_wal': 28}, 27, 101, 101, 9, 14))
        self.assertEqual(sq['llm_text']['text_logs']['choices'], {'sync_normal_wal': 10, 'sync_off_wal': 20})
        self.assertEqual(sq['llm_text']['text_logs']['n'], 30)
        self.assertEqual(sq['llm_text']['text_docs']['choices'], {'sync_off_wal': 30})
        self.assertEqual(sq['llm_text_added_models']['text_full']['choices'],
                         {'sync_off_wal': 30, 'sync_normal_wal': 9})
        self.assertEqual(sq['llm_text_added_models']['text_docs']['choices'], {'sync_off_wal': 40})
        self.assertEqual(sq['llm_no_evidence']['choices'],
                         {'sync_off_wal': 25, 'sync_normal_wal': 3, 'sync_normal_delete': 2})

    def test_kernel_relabel_contrast(self):
        rel = self.out['kernel_relabel']
        self.assertEqual((rel['n'], rel['selector'], rel['selector_choice']), (30, 's1000000_aone', 30))
        self.assertEqual(rel['name_default_rule']['true_setting'], 's1000000_aone')
        self.assertEqual(rel['name_default_rule']['paired_pct_vs_control'],
                         {'5ms': [631.2, 182.7], '8ms': [699.0, 206.4]})
        self.assertEqual((rel['retrieval_chosen'], rel['retrieval_citations'], rel['overstated_proxy']),
                         (152, 152, 18))

    def test_summary_and_table(self):
        s = self.out['summary']
        self.assertEqual(s['kernel_naive_prior_optimal'], [6, 50])
        self.assertEqual(s['kernel_llm_full_optimal'], [45, 50])
        self.assertEqual(s['kernel_restricted_selector_optimal_windows'], [6, 10])
        self.assertEqual(s['sqlite_restricted_wrong_windows'], [2, 10])
        self.assertEqual(s['sqlite_llm_text_full_best'], [28, 28])
        self.assertEqual(s['sqlite_text_full_selective_grounding'], [27, 28, 101, 101, 9])
        self.assertEqual(s['sqlite_default_rule_loses_pct'], [200.2, 61.4])
        self.assertTrue(s['sqlite_default_rule_ci_excludes_zero'])
        self.assertTrue(s['positive_value_over_default_or_restricted'])
        self.assertTrue(s['no_measured_task_beats_full_selector'])
        self.assertTrue(s['selective_grounding_persists_in_success'])
        self.assertEqual((PAPER/'success-contrast.tex').read_text(), sc.tex(self.out))


if __name__ == '__main__':
    unittest.main()
