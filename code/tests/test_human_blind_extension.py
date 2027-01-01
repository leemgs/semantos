"""Checks for the second blind reading, the unseen 106 sample and the reader evaluation.

The completed sheets must score to the committed JSON and tables, validate against
the released key, and be reported honestly in the paper and appendix.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT / 'paper'
EVAL = ROOT / 'code/evaluation'
sys.path.insert(0, str(EVAL))

import score_human_blind_extension as sbe  # noqa: E402


class HumanBlindExtensionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = PAPER / 'annotation-blind-extension'
        cls.sheet1 = cls.dir / 'sheet1_oos_and_iaa_completed.csv'
        cls.sheet2 = cls.dir / 'sheet2_reader_eval_completed.csv'
        cls.key = cls.dir / 'extension_key.json'
        cls.committed = json.loads(
            (EVAL / 'results/blind-extension/summary.json').read_text())
        cls.res = sbe.score(cls.sheet1, cls.sheet2, cls.key, EVAL / 'results', PAPER)

    def test_committed_json_regenerates_from_returned_sheets(self):
        self.assertEqual(self.res, self.committed)

    def test_validation_and_integrity(self):
        v1 = self.res['validation']['sheet1']
        self.assertEqual((v1['rows'], v1['labeled'], v1['yes'], v1['no'], v1['unclear'],
                          v1['missing']), (65, 65, 45, 20, 0, 0))
        self.assertTrue(v1['ids_match_key'])
        self.assertTrue(v1['explanations_match_key_sha256'])
        self.assertTrue(v1['labels_valid'])
        self.assertTrue(v1['yes_have_error_type'])
        self.assertTrue(v1['no_have_empty_error_type'])
        self.assertTrue(v1['existing_taskb_labels_match_released_sheet'])
        self.assertEqual(v1['error_types'],
                         {'quantifier_or_frequency': 12, 'range_or_extremum': 3,
                          'superlative_or_comparison': 10, 'table_attribution': 1,
                          'unsupported_significance': 8, 'wrong_unit': 4, 'wrong_value': 7})
        self.assertEqual((v1['duplicate_text_groups'], v1['duplicate_text_rows'],
                          v1['duplicate_groups_inconsistent']), (2, 6, 2))
        v2 = self.res['validation']['sheet2']
        self.assertEqual((v2['rows'], v2['all_filled'], v2['values_valid'],
                          v2['texts_match_key_sha256'], v2['ties'], v2['both'], v2['none']),
                         (28, True, True, True, 0, 0, 1))
        self.assertTrue(all(self.res['validation']['unseen_integrity'].values()))

    def test_taskb_iaa_and_gate_agreement(self):
        tb = self.res['taskb']
        a = tb['iaa_first_vs_second']
        self.assertEqual((a['agree_count'], a['agreement'], a['kappa']),
                         (18, 0.6667, 0.3231))
        self.assertEqual(a['confusion'],
                         {'both_yes': 12, 'first_no_second_yes': 7,
                          'first_yes_second_no': 2, 'both_no': 6})
        self.assertEqual((a['first_yes'], a['second_yes']), (14, 19))
        self.assertEqual((a['kappa_bootstrap'][0], a['kappa_bootstrap'][1]), (-0.0174, 0.64))
        self.assertEqual(len(a['disagreements']), 9)
        u = tb['unique_texts']
        self.assertEqual((u['n_unique_texts'], u['agree_count'], u['agreement'], u['kappa']),
                         (23, 16, 0.6957, 0.3207))
        self.assertEqual(tb['second_vs_author_verified']['agree_count'], 17)
        g1, g2 = tb['gate_vs_first'], tb['gate_vs_second']
        self.assertEqual((g1['accuracy_count'], g1['accuracy'], g1['kappa']),
                         (26, 0.963, 0.9256))
        self.assertEqual((g2['accuracy_count'], g2['accuracy'], g2['kappa']),
                         (17, 0.6296, 0.2241))
        self.assertEqual(g2['confusion'], {'tp': 12, 'fp': 3, 'fn': 7, 'tn': 5})

    def test_unseen_sample(self):
        un = self.res['unseen']
        self.assertEqual(un['confusion'], {'tp': 22, 'fp': 2, 'fn': 4, 'tn': 10})
        self.assertEqual((un['accuracy_count'], un['accuracy'], un['kappa']),
                         (32, 0.8421, 0.6503))
        self.assertEqual((un['tpr'], un['fpr'], un['ppv'], un['f1']),
                         (0.8462, 0.1667, 0.9167, 0.88))
        self.assertEqual(un['accuracy_wilson'], [0.8421, 0.6958, 0.9256])
        self.assertEqual(un['accuracy_cp'], [0.6875, 0.9398])
        self.assertEqual(un['tpr_wilson'], [0.8462, 0.6647, 0.9385])
        self.assertEqual(un['fpr_wilson'], [0.1667, 0.047, 0.448])
        self.assertEqual(un['ppv_wilson'], [0.9167, 0.7415, 0.9768])
        self.assertEqual(un['proxy']['confusion'], {'tp': 15, 'fp': 1, 'fn': 11, 'tn': 11})
        self.assertEqual((un['proxy']['accuracy'], un['proxy']['kappa']), (0.6842, 0.4031))
        self.assertEqual(un['mcnemar_vs_proxy']['exact_p'], 0.070312)
        self.assertEqual((un['mcnemar_vs_proxy']['only_gate_correct'],
                          un['mcnemar_vs_proxy']['only_proxy_correct']), (7, 1))
        ps = un['post_stratified_106']
        self.assertEqual((ps['human_rate'], ps['accuracy'], ps['tpr'], ps['fpr'], ps['ppv']),
                         (0.7104, 0.8519, 0.8473, 0.1368, 0.9382))
        self.assertEqual(un['by_completeness']['complete']['accuracy'], 0.8529)
        self.assertEqual(un['by_completeness']['incomplete']['accuracy'], 0.75)
        self.assertEqual((len(un['errors']['fn']), len(un['errors']['fp'])), (4, 2))

    def test_combined65(self):
        c = self.res['combined65']
        self.assertEqual(c['with_first_taskb_labels']['confusion'],
                         {'tp': 36, 'fp': 3, 'fn': 4, 'tn': 22})
        self.assertEqual((c['with_first_taskb_labels']['accuracy'],
                          c['with_first_taskb_labels']['kappa']), (0.8923, 0.7742))
        self.assertEqual(c['with_second_taskb_labels']['confusion'],
                         {'tp': 34, 'fp': 5, 'fn': 11, 'tn': 15})
        self.assertEqual((c['with_second_taskb_labels']['accuracy'],
                          c['with_second_taskb_labels']['kappa']), (0.7538, 0.4667))

    def test_reader_evaluation(self):
        rd = self.res['reader_eval']
        o = rd['overall']
        self.assertEqual((o['more_faithful']['repaired'], o['more_faithful']['original'],
                          o['more_faithful']['tie'], o['more_faithful']['sign_p']),
                         (16, 12, 0, 0.5716))
        self.assertEqual((o['more_readable']['repaired'], o['more_readable']['original'],
                          o['more_readable']['sign_p']), (15, 13, 0.8506))
        self.assertEqual((o['better_for_decision']['repaired'],
                          o['better_for_decision']['original'],
                          o['better_for_decision']['sign_p']), (16, 12, 0.5716))
        self.assertEqual(o['any_awkward_or_false_claim'],
                         {'repaired': 12, 'original': 15, 'both': 0, 'none': 1, 'sign_p': 0.7011})
        by = rd['by_category']
        self.assertEqual((by['natural_clean_repair']['more_faithful']['repaired'],
                          by['natural_clean_repair']['more_faithful']['original']), (10, 4))
        self.assertEqual((by['natural_awkward_repair']['more_readable']['repaired'],
                          by['natural_awkward_repair']['more_readable']['original']), (4, 1))
        self.assertEqual((by['natural_overcorrection']['more_readable']['repaired'],
                          by['natural_overcorrection']['more_readable']['original']), (0, 3))
        self.assertEqual((by['benchmark_overcorrection']['more_faithful']['repaired'],
                          by['benchmark_overcorrection']['more_faithful']['original']), (1, 5))
        self.assertEqual(by['benchmark_overcorrection']['any_awkward_or_false_claim']['repaired'], 5)

    def test_tables_match_script(self):
        self.assertEqual((PAPER / 'blind-extension.tex').read_text(), sbe.render_tex(self.res))
        self.assertEqual((PAPER / 'reader-eval.tex').read_text(), sbe.render_tex_reader(self.res))
        self.assertEqual((self.dir / 'RESULTS.md').read_text(), sbe.render_md(self.res))

    def test_annotation_files_are_anonymized(self):
        bad = ['geun' + 'sik', 'leem' + 'gs', 'gm' + 'ail', 'naver' + '.com', '/work' + 'space',
               '/ho' + 'me/', 'sam' + 'sung']
        for f in ('sheet1_oos_and_iaa_completed.csv', 'sheet2_reader_eval_completed.csv',
                  'extension_key.json', 'RESULTS.md'):
            text = (self.dir / f).read_text(encoding='utf-8-sig').lower()
            for pat in bad:
                self.assertNotIn(pat, text, f'{f} contains {pat}')

    def test_paper_and_appendix_report_the_results(self):
        res = (PAPER / '050-results.tex').read_text()
        intro = (PAPER / '010-introduction.tex').read_text()
        disc = (PAPER / '060-discussion.tex').read_text()
        limit = (PAPER / '090-limitations.tex').read_text()
        app = (PAPER / '110-appendix.tex').read_text()
        abstract = (PAPER / '005-abstract.tex').read_text()
        ethics = (PAPER / '085-ethics.tex').read_text()
        self.assertIn('An author\'s blind reading agrees with the gate on 32/38 unseen ($\\kappa=0.65$)', res)
        self.assertIn("32/38 unseen with an author's blind reading ($\\kappa=0.65$)", disc)
        self.assertIn('32 of 38', app)
        self.assertIn('A deterministic gate verifies rationales without touching actions, abstaining outside its grammar (decides 2/40 documentation claims)', abstract)
        self.assertIn('agrees on 32 of 38 (84.2', app)
        self.assertIn('16/28', res)
        self.assertIn('verify rationales against the full evidence', (PAPER / '100-conclusion.tex').read_text())
        self.assertIn('12 of 28 repairs judged to carry an awkward or false claim', (PAPER / '085-ethics.tex').read_text())
        self.assertIn('17/27 ($\\kappa=0.22$) with the author reading', res)
        self.assertIn('two self-identified non-author returns', disc)
        self.assertIn('17 of 27', app)
        self.assertIn('$\\kappa=0.32$', app)
        self.assertIn('0.22', res)
        self.assertIn('57.1\\%', app)
        self.assertIn('10 of 14', app)
        self.assertIn('not an independent non-author annotator', limit)
        self.assertIn('not an independent non-author annotator', ethics)
        self.assertIn('app:blindext', app)
        self.assertIn('tab:blind-extension', app)
        self.assertIn('tab:reader-eval', app)
        self.assertIn('\\input{blind-extension.tex}', app)
        self.assertIn('\\input{reader-eval.tex}', app)
        self.assertNotIn('no human readers evaluated', limit)


if __name__ == '__main__':
    unittest.main()
