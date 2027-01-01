"""Checks for the novelty-boosting analyses (paraphrase gate, reliance
cluster audit, epsilon>0 regime map).

All numbers are read from the committed summaries and, for the constructed
benchmark, recomputed with the frozen modules; no model call or label is
created.
"""
import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT / 'paper'
EVAL = ROOT / 'code/evaluation'
sys.path.insert(0, str(EVAL))

import gate_paraphrase_audit as gpa  # noqa: E402
import paraphrase_gate as pg  # noqa: E402


class ParaphraseGateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.g = json.loads((EVAL / 'results/gate-paraphrase/summary.json').read_text())
        cls.r = json.loads((EVAL / 'results/reliance-cluster/summary.json').read_text())
        cls.e = json.loads((EVAL / 'results/epsilon-regime/summary.json').read_text())
        cls.cache = gpa.BenchmarkCache(EVAL / 'results')

    def test_frozen_hashes(self):
        vg_sha = hashlib.sha256((EVAL / 'verifier_gate.py').read_bytes()).hexdigest()
        self.assertEqual(vg_sha, 'effa9baed9b4b83504eedc2f5989caa2fceab5879a672648bedb334e010bda6d')
        self.assertEqual(self.g['frozen']['verifier_gate_sha256'], vg_sha)
        pg_sha = hashlib.sha256((EVAL / 'paraphrase_gate.py').read_bytes()).hexdigest()
        self.assertEqual(self.g['frozen']['paraphrase_gate_sha256'], pg_sha)

    def test_benchmark_closes_paraphrase_and_overflags(self):
        b = self.g['benchmark']
        self.assertEqual(b['n'], 432)
        self.assertEqual(b['strict_gate']['confusion'], {'tp': 192, 'fp': 11, 'fn': 24, 'tn': 205})
        self.assertEqual(b['structural_only']['confusion'], {'tp': 216, 'fp': 0, 'fn': 0, 'tn': 216})
        self.assertEqual(b['per_family']['comparison_paraphrase']['strict_flagged'], 0)
        self.assertEqual(b['per_family']['comparison_paraphrase']['structural_violation'], 24)
        self.assertTrue(all(v['structural_violation'] == 0 for v in b['clean_templates'].values()))

    def test_recomputed_benchmark_matches_summary(self):
        items = self.cache.items
        self.assertEqual(len(items), 432)
        viol = [it for it in items if it['kind'] == 'violation']
        clean = [it for it in items if it['kind'] == 'clean']
        self.assertEqual(len(viol), 216)
        self.assertEqual(len(clean), 216)
        strict_tp = sum(bool(it['strict_flagged']) for it in viol)
        strict_fp = sum(bool(it['strict_flagged']) for it in clean)
        self.assertEqual((strict_tp, strict_fp), (192, 11))
        struct_tp = sum('violation' in it['struct_verdicts'] for it in viol)
        struct_fp = sum('violation' in it['struct_verdicts'] for it in clean)
        self.assertEqual((struct_tp, struct_fp), (216, 0))

    def test_router_sweep_and_nested(self):
        r = self.g['router']
        self.assertAlmostEqual(r['auc_paraphrase_vs_clean_by_measure']['char_cos'], 0.9722, places=3)
        self.assertAlmostEqual(r['auc_paraphrase_vs_clean_by_measure']['tfidf_cos'], 0.8881, places=3)
        op = self.g['operating_points']
        self.assertAlmostEqual(op['0.5']['tpr'], 0.9907, places=4)
        self.assertAlmostEqual(op['0.5']['fpr'], 0.0185, places=4)
        self.assertEqual(op['0.0']['tpr'], 1.0)
        self.assertEqual(op['0.0']['fpr'], 0.0)
        self.assertEqual(self.g['nested_source']['out_of_fold']['confusion'],
                         {'tp': 216, 'fp': 0, 'fn': 0, 'tn': 216})
        self.assertEqual(self.g['nested_template']['out_of_fold']['confusion'],
                         {'tp': 216, 'fp': 0, 'fn': 0, 'tn': 216})
        self.assertTrue(all(v['theta'] == 0.0 for v in self.g['nested_source']['chosen'].values()))
        self.assertTrue(all(v['theta'] == 0.0 for v in self.g['nested_template']['chosen'].values()))

    def test_human_sets_and_claims(self):
        h = self.g['human']
        h5, h0 = h['theta_0.5'], h['theta_0.0']
        self.assertEqual(h5['blind60']['confusion'], {'tp': 30, 'fp': 3, 'fn': 0, 'tn': 27})
        self.assertAlmostEqual(h5['blind60']['kappa'], 0.90, places=3)
        self.assertEqual(h0['blind60']['confusion'], {'tp': 27, 'fp': 3, 'fn': 3, 'tn': 27})
        self.assertAlmostEqual(h0['blind60']['kappa'], 0.80, places=3)
        self.assertEqual(h0['blind60']['n_abstain'], 3)
        self.assertEqual(h0['taskb27']['confusion'], {'tp': 14, 'fp': 1, 'fn': 0, 'tn': 12})
        c = self.g['claims97']
        self.assertAlmostEqual(c['structural_coverage'], 0.7835, places=3)
        pc = c['structural_on_parsed_claims']
        self.assertEqual(pc['confusion'], {'tp': 28, 'fp': 1, 'fn': 6, 'tn': 41})
        self.assertAlmostEqual(pc['kappa'], 0.8111, places=3)

    def test_paper_quotes_structural_layer(self):
        res = (PAPER / '050-results.tex').read_text()
        for t in ('24/24', '11/216', '0/24 to 24/24', 'tab:gate-boundary', '54/60', '0.80'):
            self.assertIn(t, res)
        self.assertIn('\\input{gate-boundary.tex}', (PAPER / '110-appendix.tex').read_text())  # table moved to Appendix Y in R6
        self.assertIn('\\input{regime-map.tex}', res)


class RelianceClusterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = json.loads((EVAL / 'results/reliance-cluster/summary.json').read_text())

    def test_non_estimable_cause(self):
        ne = self.r['non_estimable']
        self.assertEqual(ne['two_by_two'], {'cites_table_all_and_nonestimable': 5,
                                            'cites_table_all_and_estimable': 0,
                                            'not_all_table_and_nonestimable': 0,
                                            'not_all_table_and_estimable': 5})
        self.assertAlmostEqual(ne['fisher_exact_two_sided_p'], 0.007937, places=5)
        self.assertTrue(ne['all_non_estimable_seeds_cite_the_single_table_item'])
        self.assertEqual(len(ne['non_estimable_models']), 5)

    def test_units_and_intervals(self):
        p = self.r['pooled_units']
        s = p['seed_level']
        self.assertEqual((s['n'], s['cited_only'], s['both'], s['uncited_only'], s['neither']), (24, 5, 5, 0, 14))
        self.assertAlmostEqual(s['wilson95'][1], 0.0924, places=4)
        self.assertAlmostEqual(s['cp95'][0], 0.0713, places=4)
        self.assertEqual(s['icc_deff_by_model']['icc'], 1.0)
        self.assertAlmostEqual(s['icc_deff_by_model']['deff'], 4.8, places=2)
        e = p['explanation_level']
        self.assertEqual((e['n_units'], e['cited_only_units']), (13, 1))
        self.assertAlmostEqual(e['cp95'][0], 0.0019, places=4)
        m = p['model_level']
        self.assertEqual((m['n_models'], m['models_with_cited_only']), (5, 1))
        self.assertAlmostEqual(m['cp95'][0], 0.0051, places=4)
        self.assertAlmostEqual(m['cp95'][1], 0.7164, places=4)

    def test_phi4_profile_and_redesign(self):
        prof = {row['model']: row for row in self.r['phi4_mechanism']['estimable_profile']}
        self.assertEqual(prof['Phi-4']['quoted_ratio'], 1.0)
        self.assertEqual(prof['Phi-4']['cited_values_quoted_in_explanation'], 6)
        self.assertEqual(prof['Phi-4']['post_cited_deletion_choice'], 's50000_aone')
        self.assertEqual(prof['Phi-4']['post_uncited_deletion_choice'], 's50000_aall')
        pooled = self.r['redesign']['pooled']
        self.assertEqual((pooled['A']['seed_level']['n'], pooled['A']['seed_level']['cited_only']), (32, 6))
        self.assertEqual((pooled['A']['explanation_level']['n_units'],
                          pooled['A']['explanation_level']['cited_only_units']), (23, 2))
        self.assertEqual((pooled['B']['seed_level']['n'], pooled['B']['seed_level']['cited_only']), (35, 5))
        self.assertEqual((pooled['B']['explanation_level']['n_units'],
                          pooled['B']['explanation_level']['cited_only_units']), (28, 1))

    def test_claim_sampling_reference(self):
        c = self.r['claim_sampling_reference']
        self.assertEqual((c['n97_misstated']['k'], c['n97_misstated']['n']), (41, 97))
        self.assertAlmostEqual(c['cluster_sentence']['deff'], 1.857, places=3)

    def test_paper_quotes_reliance_units(self):
        res = (PAPER / '050-results.tex').read_text()
        for t in ('Fisher $p=0.008$', '1/13 explanation units', '1/5 models', 'CP 0.5--71.6\\%',
                  'ICC 1.0', 'app:relianceunits'):
            self.assertIn(t, res)
        app = (PAPER / '110-appendix.tex').read_text()
        for t in ('tab:reliance-units', 'app:relianceunits', '0.0079',
                  '2 of 23 explanation units', '1 of 28 explanation units'):
            self.assertIn(t, app)


class EpsilonRegimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.e = json.loads((EVAL / 'results/epsilon-regime/summary.json').read_text())

    def test_proposition_statements(self):
        st = self.e['proposition']['statements']
        text = json.dumps(st)
        self.assertIn('2 eps', text)
        self.assertIn('rho', text.lower())

    def test_regime_numbers(self):
        r = self.e['regimes']
        k = r['kernel_full']
        self.assertEqual(k['answers'], 50)
        self.assertEqual(k['decision']['optimal'], 45)
        self.assertEqual((k['selector_error_block']['blocks_selector_not_best'],
                          k['selector_error_block']['blocks']), (3, 20))
        self.assertEqual(k['retrieval_chosen'], [252, 260])
        self.assertEqual(k['claims_all_variants'], [41, 97])
        s = r['sqlite_conflict']
        self.assertEqual(s['answers'], 27)
        self.assertEqual(s['decision']['follows_runs'], 21)
        self.assertEqual(s['decision']['value_ci'], [-47.3, 6.1])
        self.assertEqual(s['decision']['value_upper95'], 6.1)
        self.assertEqual(s['claims_misstated'], [13, 21])
        self.assertEqual(r['kernel_no_evidence']['decision']['optimal'], 6)
        self.assertEqual(r['kernel_4ms']['selector_error_block']['blocks_selector_not_best'], 5)

    def test_sqlite_formats_and_agreeing(self):
        r = self.e['regimes']
        f = r['sqlite_formats']['follows_runs']
        self.assertEqual(f['json'], [21, 27])
        self.assertEqual(f['prose_logs'], [10, 30])
        self.assertEqual(f['logs_docs'], [0, 28])
        self.assertEqual(f['docs_only'], [0, 30])
        self.assertEqual(f['logs_neutral'], [15, 30])
        self.assertEqual(f['added_logs'], [14, 40])
        self.assertEqual(f['added_logs_docs'], [9, 39])
        self.assertEqual(f['added_docs'], [0, 40])
        a = r['agreeing_free_choice']['decision']
        self.assertEqual((a['match_selector'], a['n']), (405, 410))

    def test_paper_quotes_epsilon_map(self):
        res = (PAPER / '050-results.tex').read_text()
        for t in ('tab:regime-map', '-20.6\\pm26.7\\%', 'prop:epsilon'):
            self.assertIn(t, res)
        self.assertIn('28/41 (68.3\\%) against 4/36 (11.1\\%)', (PAPER / '005-abstract.tex').read_text())
        app = (PAPER / '110-appendix.tex').read_text()
        for t in ('prop:epsilon', 'tab:regime-detail', 'app:epsilon'):
            self.assertIn(t, app)


if __name__ == '__main__':
    unittest.main()
