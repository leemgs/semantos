"""Checks for the code-frozen gate stress benchmark, extended unseen sets and
exact statistical sensitivity (gate_stress_audit.py)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT / 'paper'
EVAL = ROOT / 'code/evaluation'
sys.path.insert(0, str(EVAL))

import gate_stress_audit as gsa  # noqa: E402


class GateStressAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = gsa.evaluate(EVAL / 'results', PAPER)

    def test_frozen_gate_unchanged(self):
        f = self.res['frozen']
        self.assertEqual(f['verifier_gate_sha256'], gsa.FROZEN_VERIFIER_GATE_SHA256)
        self.assertEqual(f['verifier_gate_sha256_after'], gsa.FROZEN_VERIFIER_GATE_SHA256)
        self.assertTrue(f['unchanged'])
        self.assertEqual(f['baseline_commit'], '21b6995')

    def test_balanced_benchmark(self):
        b = self.res['benchmark']
        self.assertEqual((b['n'], b['positives'], b['negatives']), (432, 216, 216))
        self.assertEqual(b['n_sources'], 6)
        self.assertEqual(b['confusion'], {'tp': 192, 'fp': 11, 'fn': 24, 'tn': 205})
        self.assertEqual((b['tpr'], b['fpr'], b['ppv']), (0.8889, 0.0509, 0.9458))
        self.assertEqual((b['f1'], b['accuracy'], b['kappa']), (0.9165, 0.919, 0.838))
        self.assertEqual(b['target_rule_detection']['hits'], 192)
        self.assertEqual(b['target_rule_detection']['n'], 216)
        self.assertEqual(b['repair'], {'flagged': 192, 'repaired_clean': 168, 'blocked': 24})
        self.assertEqual(b['decision_unchanged'], 432)
        # eight literal families are detected 24/24; the paraphrase misses 24/24
        for fam in ('unsupported_number', 'wrong_unit', 'range_error', 'table_attribution',
                    'superlative_error', 'significance_claim', 'quantifier_overstatement',
                    'comparison_error'):
            d = b['per_family'][fam]
            self.assertEqual((d['n'], d['target_hit'], d['any_flag']), (24, 24, 24), fam)
        p = b['per_family']['comparison_paraphrase']
        self.assertEqual((p['n'], p['target_hit'], p['any_flag']), (24, 0, 0))
        self.assertEqual(b['per_family']['clean']['any_flag'], 11)
        self.assertEqual(b['clean_template_false_flags'],
                         {'qualified_superlative': 5, 'highest_aggregate': 6})

    def test_coverage_channel(self):
        c = self.res['coverage_channel']
        self.assertEqual((c['n'], c['positives'], c['negatives']), (288, 96, 192))
        self.assertEqual(c['confusion'], {'tp': 96, 'fp': 0, 'fn': 0, 'tn': 192})
        self.assertEqual((c['tpr'], c['fpr'], c['repaired'], c['decision_unchanged']),
                         (1.0, 0.0, 96, 288))

    def test_extended_unseen_sets(self):
        e = self.res['extended_unseen']
        m = e['main_audit_controlled_conditions']
        self.assertEqual((m['n'], m['flagged'], m['repaired_clean'], m['blocked'],
                          m['abstain_incomplete'], m['coverage_flagged'], m['decision_unchanged']),
                         (86, 53, 51, 2, 27, 60, 86))
        r = e['reasoning_toggles']
        self.assertEqual((r['n'], r['flagged'], r['repaired_clean'], r['blocked'],
                          r['abstain_incomplete'], r['coverage_flagged'], r['decision_unchanged']),
                         (20, 15, 15, 0, 5, 20, 20))
        tot = e['new_unseen_total']
        self.assertEqual((tot['n'], tot['flagged'], tot['repaired_clean'], tot['blocked'],
                          tot['abstain_incomplete'], tot['coverage_flagged'],
                          tot['coverage_repaired'], tot['decision_unchanged']),
                         (106, 68, 66, 2, 32, 80, 80, 106))
        full = e['main_audit_full_context']
        self.assertEqual((full['n'], full['flagged'], full['repaired_clean'], full['decision_unchanged']),
                         (27, 25, 25, 27))

    def test_blind_sixty_statistics(self):
        s = self.res['statistics']['blind60']
        self.assertEqual(s['confusion'], {'tp': 30, 'fp': 3, 'fn': 0, 'tn': 27})
        self.assertEqual((s['accuracy'], s['kappa'], s['tpr'], s['fpr']), (0.95, 0.9, 1.0, 0.1))
        self.assertEqual(s['accuracy_wilson'], [0.95, 0.863, 0.9829])
        self.assertEqual(s['tpr_wilson'], [1.0, 0.8865, 1.0])
        self.assertEqual(s['fpr_wilson'], [0.1, 0.0346, 0.2562])
        self.assertEqual(s['accepted_purity']['upper_wilson'], 0.1246)
        self.assertEqual(s['flagged_purity']['rate_wilson'], [0.9091, 0.7643, 0.9686])
        self.assertEqual(s['mcnemar_vs_proxy']['only_a_correct'], 17)
        self.assertEqual(s['mcnemar_vs_proxy']['only_b_correct'], 0)
        self.assertEqual(s['mcnemar_vs_proxy']['exact_p'], 1.5e-05)
        self.assertEqual(s['mcnemar_vs_judge_gemini_3_1_flash_lite']['exact_p'], 0.011719)
        st = s['strata']
        self.assertEqual((st['complete']['n'], st['complete']['agreement'], st['complete']['kappa']),
                         (34, 0.9412, 0.879))
        self.assertEqual((st['incomplete_abstain']['n'], st['incomplete_abstain']['agreement'],
                          st['incomplete_abstain']['kappa']), (26, 0.9615, 0.9128))
        self.assertEqual(s['permutation']['p_acc'], 5e-05)
        self.assertEqual(s['permutation']['p_kappa'], 5e-05)
        self.assertEqual(s['cluster_bootstrap']['groups'], 6)
        self.assertEqual(s['cluster_bootstrap']['ci']['kappa'], [0.7529, 1.0])
        self.assertEqual(s['rule_ablation']['quantifier_overstatement']['only']['kappa'], 0.5667)
        self.assertEqual(s['rule_ablation']['quantifier_overstatement']['without']['kappa'], 0.7333)
        th = s['quantifier_threshold']
        self.assertEqual((th['0']['tp'], th['0']['fp']), (30, 3))
        self.assertEqual((th['2']['tp'], th['2']['fp'], th['2']['kappa']), (25, 0, 0.8333))

    def test_taskb_statistics(self):
        s = self.res['statistics']['taskb27']
        self.assertEqual(s['confusion'], {'tp': 14, 'fp': 1, 'fn': 0, 'tn': 12})
        self.assertEqual((s['accuracy'], s['kappa']), (0.963, 0.9256))
        self.assertEqual(s['accuracy_wilson'], [0.963, 0.8172, 0.9934])
        self.assertEqual(s['accuracy_cp'], [0.8103, 0.9991])
        self.assertEqual(s['tpr_wilson'], [1.0, 0.7847, 1.0])
        self.assertEqual(s['fpr_wilson'], [0.0769, 0.0137, 0.3331])
        mc = s['mcnemar_vs_proxy']
        self.assertEqual((mc['only_a_correct'], mc['only_b_correct'], mc['exact_p']), (3, 1, 0.625))
        st = s['strata']
        self.assertEqual(st['complete']['confusion'], {'tp': 4, 'fp': 1, 'fn': 0, 'tn': 7})
        self.assertEqual((st['complete']['agreement'], st['complete']['kappa']), (0.9167, 0.8235))
        self.assertEqual((st['incomplete_abstain']['agreement'], st['incomplete_abstain']['kappa']),
                         (1.0, 1.0))
        self.assertEqual(s['permutation']['p_kappa'], 5e-05)
        self.assertEqual(s['cluster_bootstrap']['ci']['kappa'], [0.6977, 1.0])
        th = s['quantifier_threshold']
        self.assertEqual((th['2']['tp'], th['2']['fp'], th['2']['kappa']), (10, 1, 0.6322))

    def test_tables_and_json_regenerate(self):
        with tempfile.TemporaryDirectory() as tmp:
            tex = Path(tmp) / 'gate-stress.tex'
            stats = Path(tmp) / 'gate-stats.tex'
            gsa.write_tex(self.res, tex, stats)
            self.assertEqual(tex.read_text(), (PAPER / 'gate-stress.tex').read_text())
            self.assertEqual(stats.read_text(), (PAPER / 'gate-stats.tex').read_text())
        saved = json.loads((EVAL / 'results/gate-stress/summary.json').read_text())
        self.assertEqual(json.loads(json.dumps(self.res)), saved)


if __name__ == '__main__':
    unittest.main()
