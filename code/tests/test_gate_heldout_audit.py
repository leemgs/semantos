"""Checks for the held-out gate evaluation and the 270-item variant audit."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT / 'paper'
EVAL = ROOT / 'code/evaluation'
sys.path.insert(0, str(EVAL))

import verifier_gate_heldout as vgh  # noqa: E402
import variant_claim_audit as vca  # noqa: E402


class HeldoutGateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = vgh.evaluate(EVAL / 'results', PAPER)

    def test_sqlite_taskb_human_labels(self):
        t = self.res['sqlite_taskb']
        g = t['gate']
        self.assertEqual((t['n'], t['human_positive'], t['flagged']), (27, 14, 15))
        self.assertEqual(g['confusion'], {'tp': 14, 'fp': 1, 'fn': 0, 'tn': 12})
        self.assertEqual((g['agreement'], g['kappa']), (0.963, 0.9256))
        self.assertEqual((t['repaired_clean'], t['blocked']), (15, 0))
        self.assertEqual((t['abstain_incomplete'], t['decision_unchanged']), (15, 27))
        self.assertEqual((t['training_table_subset'], t['training_table_flagged']), (9, 9))
        # the automatic proxy misses 3 of the 14 human positives
        self.assertEqual(t['proxy']['confusion'], {'tp': 11, 'fp': 0, 'fn': 3, 'tn': 13})
        self.assertEqual(t['by_completeness']['complete']['confusion'],
                         {'tp': 4, 'fp': 1, 'fn': 0, 'tn': 7})
        self.assertEqual(t['by_completeness']['incomplete_abstain']['confusion'],
                         {'tp': 10, 'fp': 0, 'fn': 0, 'tn': 5})
        self.assertEqual(t['conflict_regime']['training_table_min'], 'sync_off_wal')
        self.assertEqual(t['conflict_regime']['retrieval_block_wins'],
                         {'sync_normal_wal': 8, 'sync_off_wal': 2})

    def test_unlabeled_heldout_sets_and_total(self):
        self.assertEqual((self.res['kernel_instances']['n'], self.res['kernel_instances']['flagged'],
                          self.res['kernel_instances']['repaired_clean'],
                          self.res['kernel_instances']['blocked']), (90, 64, 59, 5))
        self.assertEqual((self.res['text_matrix_added_hosts']['n'],
                          self.res['text_matrix_added_hosts']['flagged'],
                          self.res['text_matrix_added_hosts']['repaired_clean']), (139, 70, 68))
        self.assertEqual((self.res['text_controls']['n'], self.res['text_controls']['flagged']), (86, 54))
        self.assertEqual((self.res['assigned_decision']['n'], self.res['assigned_decision']['flagged']),
                         (89, 66))
        tot = self.res['heldout_total']
        self.assertEqual((tot['n'], tot['flagged'], tot['repaired_clean'], tot['blocked'],
                          tot['abstain_incomplete'], tot['coverage_flagged'], tot['coverage_repaired'],
                          tot['decision_unchanged']), (431, 269, 262, 7, 214, 325, 325, 431))

    def test_paper_table_matches_regenerated(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'gate-heldout.tex'
            vgh.write_tex(self.res, out)
            self.assertEqual(out.read_text(), (PAPER / 'gate-heldout.tex').read_text())

    def test_summary_json_regenerates(self):
        saved = json.loads((EVAL / 'results/verifier-gate-heldout/summary.json').read_text())
        self.assertEqual(json.loads(json.dumps(self.res)), saved)


class VariantAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = vca.evaluate(EVAL / 'results', PAPER)

    def test_blind_sixty_audit(self):
        b = self.res['blind60']
        s = b['stats']
        self.assertEqual((s['n'], s['flagged'], s['passed'], s['repaired_clean'], s['blocked']), (60, 33, 27, 33, 0))
        self.assertEqual(b['gate_vs_human']['kappa'], 0.9)
        self.assertEqual(b['atomic_checks']['blind_human_positive_flagged'], 30)
        self.assertEqual(b['atomic_checks']['blind_quotes_found'], 30)
        self.assertEqual(b['atomic_checks']['blind_quotes_touched'], 25)
        self.assertEqual(b['atomic_checks']['blind_quotes_remaining_after'], 9)
        self.assertEqual(s['changed_chars'] / s['original_chars'] < 0.06, True)

    def test_nonblind_270_audit(self):
        nb = self.res['nonblind270']
        s = nb['stats']
        self.assertEqual((s['n'], s['flagged'], s['passed'], s['repaired_clean'], s['blocked']), (270, 148, 122, 146, 2))
        self.assertEqual((s['coverage_flagged'], s['coverage_repaired'], s['decision_unchanged']), (200, 200, 270))
        self.assertEqual(nb['rules']['quantifier_overstatement'], 96)
        self.assertEqual(nb['rules']['significance_claim'], 61)
        self.assertEqual(nb['rules']['superlative_error'], 13)
        self.assertEqual(nb['rules']['range_error'], 16)
        self.assertEqual((nb['atomic_checks']['decimal_tokens'],
                          nb['atomic_checks']['decimal_tokens_unsupported']), (1015, 3))
        # every numeric repair is evidence-derived or a declared block count
        for rule, d in nb['per_rule_repair'].items():
            self.assertEqual(d['checked'], d['ok'], rule)
        # sentence preservation and decision invariance
        self.assertEqual(s['sentences_preserved'], s['flagged'])
        self.assertEqual(s['entities_preserved'], 147)
        self.assertTrue(s['changed_chars'] / s['original_chars'] < 0.06)
        # every rule family in the audit's claim table is present
        self.assertEqual(nb['atomic_checks']['quantifier_flags'], 113)
        self.assertEqual(nb['atomic_checks']['significance_flags'], 61)
        self.assertEqual(nb['atomic_checks']['superlative_flags'], 13)
        self.assertEqual(nb['atomic_checks']['range_flags'], 20)

    def test_paper_table_matches_regenerated(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'gate-audit.tex'
            vca.write_tex(self.res, out)
            self.assertEqual(out.read_text(), (PAPER / 'gate-audit.tex').read_text())


if __name__ == '__main__':
    unittest.main()
