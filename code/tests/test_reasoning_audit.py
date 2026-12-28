"""Checks for the reasoning-toggle audit (reading saved full-context pairs only)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EVAL = ROOT / 'code/evaluation'
RES = EVAL / 'results/reasoning-audit'
sys.path.insert(0, str(EVAL))

import reasoning_audit as ra  # noqa: E402


class ReasoningAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.saved = json.loads((RES / 'summary.json').read_text())
        with tempfile.TemporaryDirectory() as d:
            cls.res = ra.evaluate(d)

    def test_reproducible_from_saved_records(self):
        self.assertEqual(self.res, self.saved)

    def test_no_api_call_and_inventory(self):
        self.assertEqual(self.res['source']['cost_this_audit_usd'], 0.0)
        inv = self.res['inventory']
        self.assertEqual(inv['within_model_toggles']['pairs'], 20)
        self.assertEqual(inv['main_audit_reasoning_tokens']['Gemini-3.8-Flash']['mean'], 492.8)
        self.assertEqual(inv['main_audit_reasoning_tokens']['Gemini-3.1-Pro']['mean'], 1098.2)
        self.assertEqual(inv['main_audit_reasoning_tokens']['DeepSeek-V3.2']['mean'], 0.0)
        self.assertGreaterEqual(len(inv['gaps']), 4)

    def test_pooled_totals(self):
        tot = self.res['pooled']['totals']
        o, t = tot['original'], tot['toggled']
        self.assertEqual((o['selector_choice'], t['selector_choice']), (20, 20))
        self.assertEqual((o['one_sided_answers'], t['one_sided_answers']), (20, 20))
        self.assertEqual((o['contrary_citations'], t['contrary_citations']), (0, 0))
        self.assertEqual((o['retrieval_citations'], t['retrieval_citations']), (101, 85))
        self.assertEqual((o['overstated_explanations'], t['overstated_explanations']), (16, 12))
        self.assertEqual((o['explanations_with_range_errors'], t['explanations_with_range_errors']), (5, 1))
        self.assertEqual((o['auto_flagged_explanations'], t['auto_flagged_explanations']), (16, 13))
        self.assertEqual((o['gate_flagged_explanations'], t['gate_flagged_explanations']), (20, 15))

    def test_paired_tests_and_floor(self):
        p = self.res['pooled']['mcnemar_exact_p']
        self.assertEqual(p['gate_flagged'], 0.0625)  # 5 discordant pairs: the 5-pair floor
        self.assertEqual(p['overstated'], 0.2891)
        for arm in self.res['arms']:
            self.assertEqual(arm['original']['answers'], 5)
            self.assertEqual(arm['toggled']['answers'], 5)
            self.assertGreaterEqual(arm['toggled']['gate_flagged_explanations'], 3)

    def test_table_tex_matches_committed(self):
        tex = (ROOT / 'paper/reasoning-audit.tex').read_text()
        self.assertIn('All 20 pairs', tex)
        self.assertIn('20$\\to$20/20', tex)
    def test_table_tex_matches_committed(self):
        tex = (ROOT / 'paper/reasoning-audit.tex').read_text()
        self.assertIn('All 20 pairs', tex)
        self.assertIn('20$\\to$20/20', tex)
        self.assertIn('16$\\to$12', tex)
        self.assertIn('20$\\to$15', tex)

    def test_paper_reports_the_audit_numbers(self):
        app = (ROOT / 'paper/110-appendix.tex').read_text()
        body = (ROOT / 'paper/050-results.tex').read_text()
        for t in ('all 20 original and all 20 toggled answers cite only the chosen configuration',
                  '0 of 101 before, 0 of 85 after', '13 of 20 toggled explanations against 16 of 20 originals',
                  'the gate flags 15 against 20', 'p=0.45', 'p=0.0625',
                  'mean 493 and 1{,}098 reasoning tokens', 'DeepSeek-R1', '2$\\times$2 crossing'):
            self.assertIn(t, app)
        self.assertIn('reasoning leaves all 20 toggled answers one-sided and overstatement in 12/20 (16/20 before', body)


if __name__ == '__main__':
    unittest.main()
