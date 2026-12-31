"""Tests for the R3 rigor/robustness analyses (blind v2 review response).

Covers four deterministic modules that read only committed block logs, labels
and records (no model call, no new human label):

* ``scope_power_analysis.py`` - block-level counter-defaults and the power of
  the held-out replay (kernel and SQLite conflict),
* ``rule_ablation.py`` - the overstatement-label and gate-rule ablation ladder
  on the 97 claims, the blind 60 and SQLite Task B,
* ``proxy_calibration.py`` - validation of the automatic proxy on the blind 60
  and predictive-value / Rogan-Gladen correction of every proxy-scored
  comparison,
* ``structural_robustness.py`` - surface perturbations and nested hold-out of
  the structural layer, and the anatomy of the Task B re-reading (duplicate
  groups, gate disagreements).
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT / 'paper'
EVAL = ROOT / 'code/evaluation'


class R3RobustnessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sp = json.loads((EVAL / 'results/scope-power/summary.json').read_text())
        cls.ra = json.loads((EVAL / 'results/rule-ablation/summary.json').read_text())
        cls.pc = json.loads((EVAL / 'results/proxy-calibration/summary.json').read_text())
        cls.sr = json.loads((EVAL / 'results/structural-robustness/summary.json').read_text())

    def _rerun(self, script, out_name, tex_name):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            out = td / out_name
            out.mkdir()
            tex = td / tex_name
            p = subprocess.run([sys.executable, str(EVAL / script), '--out', str(out), '--tex', str(tex)],
                               cwd=EVAL, capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            return json.loads((out / 'summary.json').read_text()), tex.read_text()

    def test_scope_power_regenerates(self):
        got, tex = self._rerun('scope_power_analysis.py', 'scope-power', 'scope-power.tex')
        self.assertEqual(got, self.sp)
        self.assertEqual(tex, (PAPER / 'scope-power.tex').read_text())

    def test_rule_ablation_regenerates(self):
        got, tex = self._rerun('rule_ablation.py', 'rule-ablation', 'rule-ablation.tex')
        self.assertEqual(got, self.ra)
        self.assertEqual(tex, (PAPER / 'rule-ablation.tex').read_text())

    def test_proxy_calibration_regenerates(self):
        got, tex = self._rerun('proxy_calibration.py', 'proxy-calibration', 'proxy-calibration.tex')
        self.assertEqual(got, self.pc)
        self.assertEqual(tex, (PAPER / 'proxy-calibration.tex').read_text())

    def test_structural_robustness_regenerates(self):
        got, tex = self._rerun('structural_robustness.py', 'structural-robustness', 'structural-robustness.tex')
        self.assertEqual(got, self.sr)
        self.assertEqual(tex, (PAPER / 'structural-robustness.tex').read_text())

    def test_scope_power_numbers(self):
        kp, sq = self.sp['kernel']['pooled20'], self.sp['sqlite']
        k5, i1 = self.sp['kernel']['5ms'], self.sp['i1_4ms']
        self.assertEqual((kp['n_blocks'], kp['alt_better_blocks']), (20, 3))
        self.assertAlmostEqual(kp['mean_pct'], 162.4, places=1)
        self.assertAlmostEqual(kp['sd_pct'], 193.0, places=1)
        self.assertAlmostEqual(kp['alt_better_mean_pct'], -14.0, places=1)
        self.assertEqual(kp['n80_for_delta_pct']['20'], 733)
        self.assertEqual(kp['n80_for_delta_pct']['30'], 327)
        self.assertEqual(k5['alt_better_blocks'], 1)
        self.assertEqual(k5['n80_for_delta_pct']['20'], 604)
        self.assertEqual(sq['value_ci_pct'], [-47.3, 6.1])
        self.assertAlmostEqual(sq['mean_pct'], 20.55, places=2)
        self.assertAlmostEqual(sq['sd_pct'], 37.26, places=2)
        self.assertEqual((sq['alt_better_blocks'], sq['selector_better_blocks']), (3, 7))
        self.assertAlmostEqual(sq['selector_better_mean_pct'], 33.0, places=1)
        self.assertEqual(sq['n_for_observed_ci_excluding_zero'], 16)
        self.assertEqual(sq['n80_for_delta_pct'], {'5': 438, '10': 111, '20': 30, '30': 15, '50': 7})
        self.assertAlmostEqual(sq['power_at_n_for_observed_effect'], 0.345, places=3)
        self.assertAlmostEqual(sq['power_at_n_for_delta_pct']['20'], 0.33, places=2)
        self.assertEqual(i1['alt_better_blocks'], 5)
        self.assertEqual(self.sp['answer_level_choice_share']['optimal'], 45)
        self.assertEqual(self.sp['answer_level_choice_share']['n'], 50)

    def test_rule_ablation_numbers(self):
        lc = self.ra['ladder_claims97']
        self.assertEqual(self.ra['overstatement_classes']['quantifier'], 13)
        self.assertEqual(self.ra['overstatement_classes']['significance'], 6)
        self.assertEqual([lc[k]['misstated'] for k in ('primary', 'drop_quantifier', 'drop_significance', 'drop_both')],
                         [41, 28, 35, 22])
        self.assertEqual([lc[k]['misstated'] for k in ('annotator1', 'annotator2', 'annotator3', 'majority_non_author')],
                         [37, 38, 35, 36])
        g = lc['drop_quantifier']['gate_on_claim_fragments']
        self.assertEqual((g['tp'], g['fp'], g['fn']), (26, 13, 2))
        self.assertAlmostEqual(g['precision'], 2 / 3, places=3)
        g0 = lc['drop_both']['gate_on_claim_fragments']
        self.assertEqual((g0['tp'], g0['fp']), (20, 19))
        b = self.ra['ladder_blind60']
        self.assertEqual((b['gate_primary']['tp'], b['gate_primary']['fp'], b['gate_primary']['fn'], b['gate_primary']['tn']),
                         (30, 3, 0, 27))
        self.assertEqual((b['relax_quantifier_tol2']['tp'], b['relax_quantifier_tol2']['fp'],
                          b['relax_quantifier_tol2']['fn'], b['relax_quantifier_tol2']['tn']), (25, 0, 5, 30))
        self.assertEqual((b['drop_both']['tp'], b['drop_both']['fp'], b['drop_both']['fn'], b['drop_both']['tn']),
                         (10, 0, 20, 30))
        self.assertEqual((b['drop_significance']['tp'], b['drop_significance']['fp'], b['drop_significance']['fn'],
                          b['drop_significance']['tn']), (25, 3, 5, 27))
        t = self.ra['ladder_taskb27']
        self.assertEqual((t['gate_primary']['tp'], t['gate_primary']['fp'], t['gate_primary']['fn'], t['gate_primary']['tn']),
                         (14, 1, 0, 12))
        j = lc['primary']['judges']
        self.assertEqual(j['claim']['union_accept_misstated'], 18)
        self.assertEqual(j['union_both_conditions']['accept_misstated'], 28)
        self.assertEqual((j['claim']['min'], j['claim']['max'], j['claim']['median']), (2, 13, 3))
        self.assertEqual(j['claim']['majority_ge5_accept_misstated'], 3)
        self.assertEqual(j['sentence']['union_accept_misstated'], 20)
        jb = lc['drop_both']['judges']
        self.assertEqual(jb['claim']['union_accept_misstated'], 14)
        self.assertEqual(jb['union_both_conditions']['accept_misstated'], 16)

    def test_proxy_calibration_numbers(self):
        v = self.pc['validation_blind60']
        self.assertEqual((v['tp'], v['fp'], v['fn'], v['tn']), (14, 4, 16, 26))
        self.assertAlmostEqual(v['sensitivity'], 0.4667, places=3)
        self.assertAlmostEqual(v['specificity'], 0.8667, places=3)
        self.assertAlmostEqual(v['ppv'], 0.7778, places=3)
        self.assertAlmostEqual(v['npv'], 0.619, places=3)
        conds = {(c['set'], c['condition']): c for c in self.pc['conditions']}
        self.assertEqual(len(conds), 21)
        self.assertAlmostEqual(conds[('mitigation', 'original')]['pi_pv'], 0.6587, places=3)
        self.assertAlmostEqual(conds[('mitigation', 'verify')]['pi_pv'], 0.3942, places=3)
        self.assertAlmostEqual(conds[('mitigation', 'stats')]['pi_pv'], 0.4339, places=3)
        self.assertAlmostEqual(conds[('mitigation', 'verify+stats')]['pi_pv'], 0.381, places=3)
        self.assertFalse(conds[('mitigation', 'original')]['pi_rg_identifiable'])
        self.assertTrue(conds[('prompt-robustness', 'reversed')]['pi_rg_identifiable'])
        self.assertEqual(self.pc['ranking_summary']['n'], 15)
        self.assertEqual(self.pc['ranking_summary']['observed_holds'], 15)
        self.assertEqual(self.pc['ranking_summary']['pv_holds'], 15)
        self.assertEqual(self.pc['ranking_summary']['rg_status'], {'preserved': 12, 'tie_at_boundary': 3})
        pt = self.pc['paired_proxy_tests']['mitigation: original vs verify']
        self.assertEqual((pt['discordant_orig_only'], pt['discordant_cond_only']), (20, 0))
        self.assertLess(pt['mcnemar_exact_two_sided_p'], 1e-5)

    def test_structural_robustness_numbers(self):
        sps = {p['name']: p for p in self.sr['surface_perturbations']}
        self.assertEqual(len(sps), 12)
        stable = ('identity', 'lowercase', 'unit_micro', 'unit_words', 'greek_mu', 'p95_case', 'p95_word',
                  'whitespace', 'config_synonym', 'semicolon')
        for name in stable:
            p = sps[name]
            self.assertEqual((p['literal']['tp'], p['literal']['fp']), (192, 11), name)
            self.assertEqual((p['structural']['tp'], p['structural']['fp'], p['structural']['abstain']), (216, 0, 0), name)
            self.assertEqual((p['two_tier_0_5']['tp'], p['two_tier_0_5']['fp']), (214, 4), name)
            self.assertEqual(p['verdict_changes_vs_identity'], {'literal': 0, 'structural': 0, 'two_tier_0_5': 0}, name)
        dp = sps['discourse_prefix']
        self.assertEqual((dp['structural']['tp'], dp['structural']['fp']), (216, 0))
        self.assertEqual((dp['two_tier_0_5']['tp'], dp['two_tier_0_5']['fp']), (192, 5))
        ntp = sps['no_terminal_period']
        self.assertEqual(ntp['literal']['abstain'], 432)
        self.assertEqual((ntp['structural']['tp'], ntp['structural']['fp']), (216, 0))
        nv = self.sr['nested_validation']
        self.assertEqual((nv['nested_source']['folds'], nv['nested_template']['folds']), (6, 27))
        self.assertTrue(nv['nested_source']['all_folds_theta_zero'] and nv['nested_template']['all_folds_theta_zero'])
        self.assertEqual(nv['nested_source']['out_of_fold_confusion'], {'tp': 216, 'fp': 0, 'fn': 0, 'tn': 216})
        self.assertEqual(nv['nested_template']['out_of_fold_confusion'], {'tp': 216, 'fp': 0, 'fn': 0, 'tn': 216})

    def test_reread_anatomy(self):
        rr = self.sr['reread_anatomy']
        dc = rr['duplicate_consistency']
        self.assertEqual((dc['groups'], dc['items'], dc['recorded_conflicts_within_group']), (2, 6, 2))
        self.assertEqual(dc['aligned_relabels'], {'S03': 'Y', 'S25': 'N'})
        self.assertEqual(dc['agreement_first_vs_second'], '18/27')
        self.assertEqual(dc['agreement_first_vs_aligned'], '18/27')
        self.assertEqual(dc['aligned_second_yes'], dc['second_reading_yes'])
        g2 = rr['gate_vs_second_reading']
        self.assertEqual((g2['tp'], g2['fp'], g2['fn'], g2['tn']), (12, 3, 7, 5))
        self.assertEqual((g2['agreements'], g2['n']), (17, 27))
        self.assertEqual(rr['gate_vs_second_disagreement_on_human_disagreement'], 9)
        self.assertEqual(rr['gate_vs_second_disagreement_elsewhere'], ['S27'])
        g1 = rr['gate_vs_first_reading']
        self.assertEqual((g1['tp'], g1['fp'], g1['fn'], g1['tn']), (14, 1, 0, 12))
        self.assertEqual(g1['agreements'], 26)

    def test_paper_quotes_r3(self):
        body = ''.join((PAPER / f).read_text() for f in ('005-abstract.tex', '010-introduction.tex', '040-protocol.tex',
                                                        '050-results.tex', '060-discussion.tex', '100-conclusion.tex'))
        app = (PAPER / '110-appendix.tex').read_text()
        for t in ('nine of ten choose it: 45/50 full-context calls, 26/27 distinct answers',
                  '32/77 verified (7 of 8 local and 25 of 69 hosted)', '22/97',
                  'The union over both hypothesis conditions accepts 28 of the 41 misstated claims', 'app:ablation', 'app:proxycal', 'app:epsilon',
                  'Appendices~\\ref{app:gate}, \\ref{app:para}', 'second (author) reading',
                  'inconclusive with an upper bound', 'Table~\\ref{tab:failure-taxonomy}'):
            self.assertIn(t, body)
        self.assertNotIn('0/24; Appendix~\\ref{app:disagreement}', body)
        for t in ('tab:scope-power', 'tab:rule-ablation', 'tab:proxy-calibration', 'tab:struct-robust',
                  'tab:regime-detail-b', 'Rogan--Gladen', 'S03$\\to$Y, S25$\\to$N', 'B55',
                  'scope\\_power\\_analysis.py', 'rule\\_ablation.py', 'proxy\\_calibration.py',
                  'structural\\_robustness.py'):
            self.assertIn(t, app)

    def test_abstract_word_count(self):
        src = (PAPER / '005-abstract.tex').read_text()
        txt = src.replace('\\begin{abstract}', '').replace('\\end{abstract}', '')
        txt = (txt.replace('$\\varepsilon>0$', 'ε>0').replace('\\%', '%').replace('$\\rho>0$', 'ρ>0')
               .replace('--', '–').replace('$\\kappa=0.90$', 'κ=0.90').replace('~', ' ').replace('\\', ''))
        self.assertLessEqual(len(txt.split()), 200)


if __name__ == '__main__':
    unittest.main()
