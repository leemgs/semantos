"""Checks for the independent consistency audit of the gate's repaired
explanations (repair_consistency_audit.py)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT / 'paper'
EVAL = ROOT / 'code/evaluation'
sys.path.insert(0, str(EVAL))

import repair_consistency_audit as rca  # noqa: E402
import gate_stress_audit as gsa  # noqa: E402


class RepairConsistencyAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = rca.evaluate(EVAL / 'results', PAPER)

    def test_frozen_and_independent(self):
        self.assertEqual(self.res['frozen_verifier_gate_sha256'], gsa.FROZEN_VERIFIER_GATE_SHA256)
        self.assertTrue(self.res['frozen_unchanged'])
        self.assertTrue(self.res['auditor']['independent'])
        self.assertFalse(self.res['auditor']['reads_gate_facts_or_checks'])

    def test_sets(self):
        s = self.res['sets']
        v = s['variants330']
        self.assertEqual((v['n'], v['flagged'], v['clean_pairs'], v['blocked_pairs']), (330, 181, 179, 2))
        self.assertEqual((v['pre_any_items'], v['post_any_items'], v['clean_post_any'],
                          v['blocked_post_any']), (23, 2, 0, 2))
        self.assertEqual((v['introduced_inconsistency'], v['decision_unchanged']), (0, 330))
        self.assertEqual((v['sentences_preserved'], v['config_mentions_preserved']), (181, 179))
        self.assertEqual((v['human_negatives'], v['human_negative_flagged']), (30, 3))
        h = s['heldout431']
        self.assertEqual((h['n'], h['flagged'], h['clean_pairs'], h['blocked_pairs']), (431, 269, 262, 7))
        self.assertEqual((h['pre_any_items'], h['post_any_items'], h['clean_post_any'],
                          h['blocked_post_any']), (20, 7, 0, 7))
        self.assertEqual((h['human_negatives'], h['human_negative_flagged']), (13, 1))
        m = s['main_audit113']
        self.assertEqual((m['n'], m['flagged'], m['clean_pairs'], m['blocked_pairs']), (113, 78, 76, 2))
        self.assertEqual((m['pre_any_items'], m['post_any_items'], m['clean_post_any']), (25, 2, 0))
        r = s['reasoning20']
        self.assertEqual((r['n'], r['flagged'], r['clean_pairs'], r['pre_any_items'], r['post_any_items']),
                         (20, 15, 15, 0, 0))
        b = s['benchmark432']
        self.assertEqual((b['n'], b['flagged'], b['clean_pairs'], b['blocked_pairs']), (432, 203, 179, 24))
        self.assertEqual((b['pre_any_items'], b['post_any_items'], b['clean_post_any'],
                          b['blocked_post_any']), (96, 24, 0, 24))
        self.assertEqual((b['benchmark_clean_flagged'], b['introduced_inconsistency']), (11, 0))

    def test_union_and_residual(self):
        u = self.res['unique_natural']
        self.assertEqual((u['n'], u['flagged'], u['clean_pairs'], u['blocked_pairs']), (853, 512, 504, 8))
        self.assertEqual((u['clean_post_any'], u['blocked_post_any'], u['introduced_inconsistency'],
                          u['decision_unchanged']), (0, 8, 0, 853))
        a = self.res['all_with_benchmark']
        self.assertEqual((a['n'], a['flagged'], a['clean_pairs'], a['blocked_pairs']), (1285, 715, 683, 32))
        self.assertEqual((a['clean_post_any'], a['blocked_post_any'], a['introduced_inconsistency'],
                          a['decision_unchanged'], a['sentences_preserved'],
                          a['config_mentions_preserved'], a['negation_changed']),
                         (0, 32, 0, 1285, 715, 708, 36))
        r = self.res['residual_after_repair']
        self.assertEqual((r['repaired_clean_pairs'], r['residual_independent_items'], r['residual_rate']),
                         (683, 0, 0.0))
        self.assertEqual(r['blocked_with_independent_error'], 32)
        self.assertEqual((r['wrong_unit_pre_items'], r['wrong_unit_post_items']), (35, 0))
        self.assertEqual((r['range_pre_items'], r['range_post_items']), (67, 0))
        rc = self.res['recheck_vs_independent']
        self.assertEqual((rc['repaired_clean_gate'], rc['independent_any_after_clean'],
                          rc['blocked_gate'], rc['independent_any_after_blocked'],
                          rc['gate_passed'], rc['independent_any_in_passed']),
                         (683, 0, 32, 32, 570, 0))

    def test_over_correction_and_meaning(self):
        o = self.res['over_correction']
        self.assertEqual((o['human_labeled_negatives_flagged'], o['human_labeled_negatives'],
                          o['benchmark_clean_flagged'], o['benchmark_clean'],
                          o['introduced_inconsistency']), (4, 39, 11, 216, 0))
        m = self.res['meaning_preservation']
        self.assertEqual((m['decision_unchanged'], m['n'], m['sentences_preserved_among_flagged'],
                          m['config_mentions_preserved_among_flagged'], m['flagged_pairs'],
                          m['negation_changed_among_flagged'],
                          m['text_changed_among_flagged'], m['text_unchanged_among_flagged']),
                         (1285, 1285, 715, 708, 715, 36, 687, 28))

    def test_table_and_json_regenerate(self):
        with tempfile.TemporaryDirectory() as tmp:
            tex = Path(tmp) / 'repair-consistency.tex'
            rca.write_tex(self.res, tex)
            self.assertEqual(tex.read_text(), (PAPER / 'repair-consistency.tex').read_text())
        saved = json.loads((EVAL / 'results/repair-consistency/summary.json').read_text())
        self.assertEqual(json.loads(json.dumps(self.res)), saved)


if __name__ == '__main__':
    unittest.main()
