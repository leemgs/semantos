"""Checks for the reliance matched-deletion power analysis (claim_reliance_power.py)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT / 'paper'
EVAL = ROOT / 'code/evaluation'
sys.path.insert(0, str(EVAL))

import claim_reliance_power as crp  # noqa: E402


class ClaimReliancePowerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = crp.evaluate(EVAL / 'results')

    def test_exact_mcnemar_p(self):
        self.assertEqual(crp.exact_two_sided_mcnemar_p(0, 0), 1.0)
        self.assertEqual(crp.exact_two_sided_mcnemar_p(5, 0), 0.0625)
        self.assertEqual(crp.exact_two_sided_mcnemar_p(6, 0), 0.03125)
        self.assertAlmostEqual(crp.exact_two_sided_mcnemar_p(1, 1), 1.0)

    def test_design_accounting(self):
        d = self.res['design']
        self.assertEqual((d['models'], d['models_non_estimable'], d['models_estimable']), (10, 5, 5))
        self.assertEqual((d['seeds_non_estimable'], d['seeds_estimable'], d['seeds_total']), (25, 24, 49))
        self.assertEqual(d['non_estimable_models'],
                         ['Qwen2.5-7B', 'Qwen2.5-14B', 'DeepSeek-V3.2', 'Gemini-3.8-Flash', 'Gemini-3.1-Pro'])
        self.assertTrue(d['all_non_estimable_models_cite_a_unique_kind_in_every_valid_seed'])
        self.assertEqual(self.res['evidence_kinds'], {'table': 1, 'graph': 1, 'retrieval': 40})

    def test_observed_discordance(self):
        o = self.res['observed_estimable_summary']
        self.assertEqual((o['n'], o['cited_only'], o['uncited_only'], o['both'], o['neither']), (24, 5, 0, 5, 14))
        self.assertEqual(o['exact_two_sided_mcnemar_p'], 0.0625)
        self.assertEqual(o['models_with_cited_only'], ['Phi-4'])

    def test_power(self):
        p = self.res['power']
        self.assertEqual(p['min_attainable_two_sided_p_at_n5'], 0.0625)
        self.assertEqual(p['min_n_with_all_discordant'], 6)
        self.assertTrue(all(v == 0.0 for row in p['power_at_current_n5'].values() for v in row.values()))
        self.assertEqual([p['min_n_for_80pct_power']['0.00'][f'{d:.2f}'] for d in p['effect_sizes']],
                         [157, 78, 52, 39, 31, 25])
        self.assertEqual([p['min_n_for_80pct_power']['0.10'][f'{d:.2f}'] for d in p['effect_sizes']],
                         [817, 249, 129, 84, 60, 46])

    def test_tex_output_matches_paper(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'reliance-power.tex'
            crp.write_tex(self.res, out)
            self.assertEqual(out.read_text(), (PAPER / 'reliance-power.tex').read_text())
            self.assertIn('157 & 78 & 52 & 39 & 31 & 25', out.read_text())
            self.assertIn('817 & 249 & 129 & 84 & 60 & 46', out.read_text())

    def test_saved_summary_matches(self):
        saved = json.loads((EVAL / 'results/reliance-power/summary.json').read_text())
        self.assertEqual(saved, self.res)


if __name__ == '__main__':
    unittest.main()
