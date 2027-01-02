"""Checks for the coverage-feasibility, triage-baseline and SQLite transfer
analyses (Appendix AC).

Pins the numbers the body and Appendix AC quote: every one of the 41
cross-configuration mismatches had a sufficient cited set inside the six-ID
cap in its prompt; padding the existing list would exceed the cap; the tier
ordering is not reproduced by length or numeric density; and the frozen
tier-1 rule flags 12 of 13 misstated SQLite readings at 85.7% specificity.
No label, call or observation is created here.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EVAL = ROOT / 'code/evaluation'
sys.path.insert(0, str(EVAL))

import cited_subset_feasibility as csf  # noqa: E402

SUMMARY = EVAL / 'results' / 'model-audit-summary'
PAPER = ROOT / 'paper'


class CitedSubsetFeasibilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = csf.evaluate()
        cls.committed = json.loads(
            (SUMMARY / 'cited-subset-feasibility.json').read_text())
        cls.f = cls.s['coverage_feasibility']
        cls.t = cls.s['triage_baselines']
        cls.q = cls.s['sqlite_cross_domain_probe']

    def test_evaluate_matches_committed_json(self):
        self.assertEqual(self.s, self.committed)

    def test_coverage_feasibility_headline(self):
        f = self.f
        self.assertEqual(f['n_cross_claims'], 41)
        self.assertEqual(f['cap'], 6)
        self.assertEqual(f['answers_checked'], 102)
        self.assertEqual(f['answers_with_10_runs_per_config'], 102)
        self.assertEqual(f['claims_with_10_runs_per_config'], 41)
        self.assertEqual(f['prompt_shape_counts'], [{
            'per_config_runs': {
                's1000000_aall': 10, 's1000000_aone': 10,
                's50000_aall': 10, 's50000_aone': 10},
            'answers': 102}])
        self.assertEqual(f['compared_size_dist'],
                         {'1': 11, '2': 5, '3': 25})
        self.assertEqual(f['missing_config_count_dist'],
                         {'1': 11, '2': 7, '3': 23})
        self.assertEqual(f['total_missing_configs'], 94)
        self.assertEqual(f['minimal_sufficient_set_size_dist'],
                         {'2': 11, '3': 5, '4': 25})
        self.assertEqual(f['all_minimal_sets_within_cap'], 41)
        self.assertEqual(f['all_needed_configs_in_prompt'], 41)
        self.assertEqual(f['padding_fits_cap'], 0)
        self.assertEqual(f['additional_ids_to_pad_dist'],
                         {'1': 11, '2': 7, '3': 23})
        self.assertEqual(f['total_additional_ids_to_pad'], 94)
        self.assertEqual(f['claims_citing_no_rival_run'], 39)
        self.assertEqual(f['claims_citing_any_rival_run'], 2)

    def test_every_minimal_sufficient_set_fits_and_is_valid(self):
        for r in self.f['claims']:
            self.assertLessEqual(r['minimal_sufficient_set_size'], 6)
            self.assertTrue(r['within_cap'])
            self.assertTrue(r['all_needed_configs_in_prompt'])
            self.assertFalse(r['padding_fits_cap'])
            self.assertEqual(len(r['minimal_sufficient_ids']),
                             r['minimal_sufficient_set_size'])
            # one run per compared configuration plus the chosen one
            cfgs = {i.split('-', 3)[3] for i in r['minimal_sufficient_ids']}
            self.assertEqual(len(cfgs), len(r['minimal_sufficient_ids']))

    def test_triage_baselines(self):
        o = self.t['orderings']
        self.assertEqual(o['tier_order']['normalized_area_expected'], 0.7332)
        self.assertEqual(o['tier_order']['caught_at_21_expected'], 21.0)
        self.assertEqual(o['tier_order']['caught_at_41_expected'], 28.0)
        self.assertEqual(o['rank_and_quant']['caught_at_21_expected'], 21.0)
        self.assertEqual(o['cross_class']['caught_at_21_expected'], 14.34)
        self.assertEqual(o['quant_only']['caught_at_21_expected'], 20.05)
        self.assertEqual(o['word_count']['caught_at_21_expected'], 9.33)
        self.assertEqual(o['word_count']['normalized_area_expected'], 0.6015)
        self.assertEqual(o['numeric_tokens']['caught_at_21_expected'], 3.86)
        self.assertEqual(o['numeric_tokens']['normalized_area_expected'],
                         0.3563)
        self.assertEqual(o['char_count']['caught_at_21_expected'], 9.0)
        self.assertEqual(o['config_names']['caught_at_21_expected'], 9.16)
        self.assertEqual(o['random_order']['caught_at_21_expected'], 8.73)
        self.assertEqual(o['random_order']['caught_at_41_expected'], 17.04)

    def test_complexity_by_tier(self):
        c = self.t['complexity_by_tier']
        self.assertEqual((c['tier1']['misstated'], c['tier1']['n']), (21, 21))
        self.assertEqual(c['tier1']['numeric_tokens_mean'], 1.29)
        self.assertEqual(c['tier2']['numeric_tokens_mean'], 2.5)
        self.assertEqual(c['tier3']['numeric_tokens_mean'], 3.33)
        self.assertEqual(c['tier1']['words_mean'], 7.76)
        self.assertEqual(c['tier2']['words_mean'], 5.95)
        self.assertEqual(c['tier3']['words_mean'], 7.19)

    def test_sqlite_strict_rule(self):
        q = self.q
        self.assertEqual(q['n_explanations'], 27)
        self.assertEqual(q['n_misstated'], 13)
        self.assertEqual(q['run_following_21'], {'n': 21, 'misstated': 13})
        self.assertEqual(q['table_keeping_6'], {'n': 6, 'misstated': 0})
        a = q['strict_rule']['all_27']
        self.assertEqual((a['tp'], a['fp'], a['fn'], a['tn']),
                         (12, 2, 1, 12))
        self.assertEqual((a['sensitivity'], a['specificity'], a['ppv'],
                          a['accuracy'], a['flagged']),
                         (0.9231, 0.8571, 0.8571, 0.8889, 14))
        self.assertEqual(a['sensitivity_wilson95'], [0.6669, 0.9863])
        self.assertEqual(a['specificity_wilson95'], [0.6006, 0.9599])
        rf = q['strict_rule']['run_following_21']
        self.assertEqual((rf['tp'], rf['fp'], rf['fn'], rf['tn']),
                         (12, 2, 1, 6))
        self.assertEqual(rf['specificity'], 0.75)
        tk = q['strict_rule']['table_keeping_6']
        self.assertEqual((tk['flagged'], tk['tn']), (0, 6))
        self.assertEqual(
            [d['kind'] for d in q['strict_disagreements']],
            ['false_positive', 'false_negative', 'false_positive'])
        self.assertEqual(
            [d['model'] for d in q['strict_disagreements']],
            ['Qwen3-235B', 'Nemotron-3-Ultra-550B', 'Gemini-3.8-Flash'])

    def test_sqlite_wide_variant(self):
        w = self.q['wide_rule_sensitivity']['all_27']
        self.assertEqual((w['tp'], w['fp'], w['fn'], w['tn']),
                         (13, 7, 0, 7))
        self.assertEqual((w['sensitivity'], w['specificity'], w['ppv']),
                         (1.0, 0.5, 0.65))
        wf = self.q['wide_rule_sensitivity']['run_following_21']
        self.assertEqual((wf['tp'], wf['fp'], wf['fn'], wf['tn']),
                         (13, 7, 0, 1))

    def test_paper_text_appendix_ac(self):
        body = (PAPER / '050-results.tex').read_text()
        app = (PAPER / '110-appendix.tex').read_text()
        self.assertIn('Coverage was feasible for all 41', body)
        self.assertIn('ten runs of each configuration', body)
        self.assertIn('12/13 misstated readings at 85.7\\% specificity', body)
        self.assertIn('Table~\\ref{tab:citedsubset-feasibility}', body)
        for t in ('Coverage Feasibility and a Database-Domain Probe of the '
                  'Triage Rule (Appendix AC)',
                  '\\label{app:feasibility}',
                  '\\label{tab:citedsubset-feasibility}',
                  '\\label{tab:triage-baselines}',
                  '\\label{tab:sqlite-transfer}'):
            self.assertIn(t, app)

    def test_reference_bib_all_cited(self):
        import re
        bib = (PAPER / 'reference-data.bib').read_text()
        keys = re.findall(r'@\w+\{([^,]+),', bib)
        self.assertEqual(len(keys), 108)
        tex = ''.join(
            (PAPER / f).read_text() for f in
            ('010-introduction.tex', '015-background_related.tex',
             '030-testbed.tex', '040-protocol.tex', '050-results.tex',
             '060-discussion.tex', '110-appendix.tex'))
        cited = set()
        for m in re.finditer(r'\\cite\{([^}]*)\}', tex):
            cited.update(k.strip() for k in m.group(1).split(','))
        missing = sorted(set(keys) - cited)
        self.assertEqual(missing, [])


if __name__ == '__main__':
    unittest.main()
