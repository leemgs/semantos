"""Regression tests for retrospective comparisons on frozen records."""
import sys
import json
import subprocess
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'evaluation'))
from reviewer_sensitivity import selector_sensitivity, claim_sensitivity


class ReviewerSensitivityTest(unittest.TestCase):
    def test_controls_and_heldout_value(self):
        s = selector_sensitivity()
        self.assertEqual((s["retrieval_runs"], s["heldout_blocks"]), (32, 30))
        self.assertEqual(s["choices"]["table_only"], "sync_normal_delete")
        self.assertEqual({v for k,v in s["choices"].items() if k != "table_only"}, {"sync_normal_wal"})
        self.assertAlmostEqual(s["fixed_action_regret_pct"]["table_only"],17.481549,places=5)
        self.assertAlmostEqual(s["mean_block_oracle_regret_pct"]["table_only"],21.562,places=3)
        v = s["model_values_vs_selector"]["retrieval_mean"]
        self.assertEqual(v["kexaone"]["v_mean_pct"], 0)
        self.assertAlmostEqual(v["open_weight"]["v_mean_pct"], 3.900)
        self.assertEqual(v["open_weight"]["v_ci95"], [-6.005, 13.806])
        self.assertEqual(v["open_weight"]["a_better_blocks"],20)

    def test_citation_roster_excludes_extra_model(self):
        script = Path(__file__).resolve().parents[1] / 'evaluation/citation_analysis.py'
        result = json.loads(subprocess.check_output([sys.executable, '-B', str(script)]))
        self.assertEqual((result['models'],result['answers']),(10,50))
        self.assertEqual((result['retrieval_chosen'],result['retrieval_citations'],result['retrieval_in_first_half']),(252,260,209))
        self.assertNotIn('model-audit-kexaone',result['per_model'])

    def test_stale_rows_and_common_condition(self):
        s = claim_sensitivity()
        f = s["without_stale_source_ids"]
        self.assertEqual(s["excluded_claim_ids_zero_based"],[48,53])
        self.assertEqual((f["n"],f["verified_misstated"],f["non_author_majority_misstated"]),(95,41,36))
        self.assertAlmostEqual(f["fleiss_7_non_author"],.85209,places=5)
        full = s["full_context"]
        self.assertEqual((full["models"],full["n"],full["verified"],full["non_author_majority"]),(10,77,32,27))
        self.assertAlmostEqual(full["verified_equal_model_rate"],.56621636,places=7)
        cap = s["full_context_cap_compliant_models"]
        self.assertEqual((cap["models"],cap["n"],cap["verified"],cap["non_author_majority"]),(9,61,26,21))
        self.assertNotIn("DeepSeek-V3.2",s["cap_compliant_models"])
        self.assertAlmostEqual(cap["non_author_majority_equal_model_rate"],.56330803,places=7)


if __name__ == '__main__':
    unittest.main()
