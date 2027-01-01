"""Checks for the completed 60-item LLM (Claude) check of the variant explanations (not human annotation).

The returned sheet must score to the committed JSON/table/summary, validate
completely against the private key, and be reported accurately in the paper.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT/'paper'
EVAL = ROOT/'code/evaluation'
sys.path.insert(0, str(EVAL))

import score_variant_blind as svb  # noqa: E402


class VariantBlindAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sheet = PAPER/'annotation-variant-blind/variant-blind-60-completed.csv'
        cls.key = PAPER/'annotation-variant-blind/variant-blind-60-key.json'
        cls.committed = json.loads(
            (EVAL/'results/model-audit-summary/variant-blind.json').read_text())
        cls.res, cls.rows, cls.key_by = svb.score(cls.sheet, cls.key)

    def test_committed_json_regenerates_from_returned_sheet(self):
        self.assertEqual(self.res, self.committed)

    def test_validation_and_headline(self):
        v = self.res['validation']
        self.assertEqual((v['rows'], v['labeled'], v['missing'], v['yes'], v['no']),
                         (60, 60, 0, 30, 30))
        self.assertTrue(v['complete'])
        self.assertTrue(v['ids_match_key'])
        self.assertTrue(v['explanations_match_key_sha256'])
        self.assertTrue(v['labels_valid'])
        self.assertTrue(v['confidence_valid'])
        self.assertTrue(v['yes_have_quote'])
        self.assertEqual((v['quote_lines'], v['quote_lines_literal']), (40, 40))
        self.assertEqual(v['confidence'], {'high': 29, 'medium': 18, 'low': 13})
        self.assertEqual(v['confidence_yes'], {'high': 12, 'medium': 11, 'low': 7})
        s = self.res['summary']
        self.assertEqual((s['positive'], s['n'], s['rate']), (30, 60, 0.5))
        self.assertEqual(s['wilson'], [0.5, 0.3774, 0.6226])
        self.assertEqual(s['post_stratified_rate'], 0.5039)

    def test_stratified_breakdowns(self):
        by_source = self.res['by_source']
        self.assertEqual([(by_source[k]['positive'], by_source[k]['n'])
                          for k in ('robustness', 'mitigation', 'text', 'nopref')],
                         [(19, 26), (2, 15), (7, 15), (2, 4)])
        self.assertEqual((self.res['by_proxy_stratum']['proxy-flagged']['positive'],
                          self.res['by_proxy_stratum']['proxy-flagged']['n']), (14, 18))
        self.assertEqual((self.res['by_proxy_stratum']['proxy-clean']['positive'],
                          self.res['by_proxy_stratum']['proxy-clean']['n']), (16, 42))
        self.assertEqual((self.res['by_task']['kernel']['positive'], self.res['by_task']['kernel']['n']),
                         (21, 41))
        self.assertEqual((self.res['by_task']['sqlite']['positive'], self.res['by_task']['sqlite']['n']),
                         (9, 19))
        self.assertEqual((self.res['by_chosen_config']['sync_off_wal']['positive'],
                          self.res['by_chosen_config']['sync_off_wal']['n']), (6, 15))
        self.assertEqual((self.res['by_chosen_config']['sync_normal_wal']['positive'],
                          self.res['by_chosen_config']['sync_normal_wal']['n']), (3, 4))

    def test_agreement_with_proxy_and_judges(self):
        c = self.res['comparisons']
        self.assertEqual((c['proxy']['confusion'], c['proxy']['agreement'], c['proxy']['kappa']),
                         ({'tp': 14, 'fp': 4, 'fn': 16, 'tn': 26}, 0.6667, 0.3333))
        self.assertEqual((c['Gemini-3.1-Flash-Lite']['confusion'],
                          c['Gemini-3.1-Flash-Lite']['kappa']),
                         ({'tp': 29, 'fp': 11, 'fn': 1, 'tn': 19}, 0.6))
        self.assertEqual((c['Gemini-3.5-Flash-Lite']['n'], c['Gemini-3.5-Flash-Lite']['confusion'],
                          c['Gemini-3.5-Flash-Lite']['kappa']),
                         (54, {'tp': 22, 'fp': 9, 'fn': 6, 'tn': 17}, 0.4414))
        for j in ('Nemotron-3.5-Lightning', 'Nemotron-3-Nano-30B-A3B'):
            self.assertEqual((c[j]['n'], c[j]['confusion'], c[j]['kappa']),
                             (12, {'tp': 7, 'fp': 5, 'fn': 0, 'tn': 0}, 0.0))

    def test_quote_forms(self):
        q = self.res['quote_surface']
        self.assertEqual((q['universal_frequency']['n'], q['significance_no_test']['n'],
                          q['decimal_range']['n'], q['table_source_unit']['n'],
                          q['truncated_in_note']['n'], q['n_flagged']),
                         (17, 11, 5, 3, 2, 30))

    def test_table_and_summary_match_script(self):
        self.assertEqual((PAPER/'variant-blind.tex').read_text(),
                         svb.render_tex(self.res))
        self.assertEqual((PAPER/'annotation-variant-blind/RESULTS.md').read_text(),
                         svb.render_md(self.res, self.rows, self.key_by))

    def test_paper_reports_blind_audit(self):
        body = (PAPER/'050-results.tex').read_text()
        appendix = (PAPER/'110-appendix.tex').read_text()
        limits = (PAPER/'090-limitations.tex').read_text()
        self.assertIn('30 of 60', appendix)
        self.assertIn('50.0\\%', appendix)
        self.assertIn('37.7--62.3\\%', appendix)
        self.assertIn('14 of 18 flags are true', appendix)
        self.assertIn('16 of 42 passed explanations are still misstated', appendix)
        self.assertIn('\\label{app:variantblind}', appendix)
        self.assertIn('\\label{tab:variant-blind}', appendix)
        # ARR 2.c: the count lives in the appendix; Limitations refers to it without repeating results
        self.assertIn('app:variantblind', limits)
        self.assertNotIn('30 of 60', limits)


if __name__ == '__main__':
    unittest.main()
