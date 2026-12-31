"""Checks for the cited-subset sufficiency analysis (cited_subset_support.py)."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EVAL = ROOT / 'code/evaluation'
sys.path.insert(0, str(EVAL))

import cited_subset_support as css  # noqa: E402


class CitedSubsetSupportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = css.evaluate()

    def test_claim_classification(self):
        s = self.s
        self.assertEqual(s['n_full_context_claims'], 77)
        self.assertEqual(s['classes'], {'table': 12, 'cross': 41, 'own': 24})
        self.assertEqual(sum(s['classes'].values()), 77)

    def test_answers(self):
        a = self.s['answers']
        self.assertEqual(a['total'], 50)
        self.assertEqual(a['citing_chosen_run'], 50)
        self.assertEqual(a['citing_rival_run'], 4)
        # only Gemini-3.1-Pro cites any rival run (4 of its 5 seeds, s50000_aone only)
        models = [m for m, v in self.s['per_model'].items()
                  if v['seeds_citing_rival_run'] > 0]
        self.assertEqual(models, ['Gemini-3.1-Pro'])
        self.assertEqual(
            self.s['per_model']['Gemini-3.1-Pro']['rival_configs_cited'],
            ['s50000_aone'])
        self.assertEqual(
            self.s['per_model']['Gemini-3.1-Pro']['seeds_citing_rival_run'], 4)

    def test_cross_configuration_claims(self):
        c = self.s['cross']
        self.assertEqual(c['n_claims'], 41)
        self.assertEqual(c['n_never_sufficient'], 41)
        self.assertEqual(c['n_sufficient_in_any_seed'], 0)
        self.assertEqual(c['n_citing_any_compared_config'], 2)
        self.assertEqual(c['n_claims_in_models_citing_no_rival_run'], 39)

    def test_table_and_own_claims(self):
        t = self.s['table']
        self.assertEqual(t['n_claims'], 12)
        self.assertEqual(t['n_all_seeds_cite_table'], 11)
        self.assertEqual(t['n_no_seed_cites_table'], 1)
        self.assertEqual(
            [x['model'] for x in t['claims_without_table_citation']],
            ['Nemotron-3-Ultra-550B'])
        o = self.s['own']
        self.assertEqual(o['n_claims'], 24)
        self.assertEqual(o['n_in_models_citing_chosen_run_all_seeds'], 24)

    def test_committed_summary_matches(self):
        p = (EVAL / 'results' / 'model-audit-summary'
             / 'cited-subset-support.json')
        committed = json.loads(p.read_text())
        self.assertEqual(committed['classes'], self.s['classes'])
        self.assertEqual(committed['cross'], self.s['cross'])
        self.assertEqual(committed['answers'], self.s['answers'])


if __name__ == '__main__':
    unittest.main()
