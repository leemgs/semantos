"""Checks for the three 2026-12-20 analyses (claim boundary, proxy-judge strata, boundary of added value).

Each module recomputes its tables from the committed results and the Round 3
reconciliation; the tests assert the quoted headline counts and that the LaTeX
tables in paper/ equal the regenerated output byte for byte.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT/'paper'
EVAL = ROOT/'code/evaluation'
sys.path.insert(0, str(EVAL))

import claim_boundary  # noqa: E402
import proxy_judge_strata  # noqa: E402
import boundary_analysis  # noqa: E402
import blind_round3 as b3  # noqa: E402


class BoundaryAnalysesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cb = claim_boundary.analyse(EVAL/'results', PAPER/'annotation-round3')
        cls.pj = proxy_judge_strata.analyse(EVAL/'results')
        cls.ba = boundary_analysis.analyse(EVAL/'results')

    def test_claim_boundary_catalog(self):
        cb = self.cb
        t, e, s = cb['taxonomy'], cb['extra_summary'], cb['expanded_sensitivity']
        self.assertEqual((t['spans_total'], t['match'], t['fragment'], t['extra'], t['nonclaim']),
                         (119, 82, 11, 21, 5))
        self.assertEqual((t['substantive_spans'], t['expanded_substantive_spans']), (114, 103))
        self.assertEqual((t['coverage_of_substantive_spans'], t['explanations_with_an_extra'],
                          t['explanations_with_only_audited_spans'], t['explanations_with_a_non_claim']),
                         (0.9035, 15, 6, 5))
        self.assertTrue(cb['evidence_check']['retrieval_runs_match_prompt_evidence'])
        self.assertTrue(cb['evidence_check']['training_means_match_prompt_evidence'])
        self.assertEqual(len(cb['extra_catalog']), 21)
        self.assertEqual(e['verdicts'], {'supported': 15, 'overstated': 6})
        self.assertEqual(e['modes'], {'ranking': 3, 'significance': 2, 'regularity': 6,
                                      'variability': 4, 'quantity': 6})
        self.assertEqual((e['local'], e['hosted']), ({'count': 4, 'overstated': 3},
                                                       {'count': 17, 'overstated': 3}))
        ev = s['expanded_verified_plus_programmatic']
        self.assertEqual((ev['misstated'], ev['n'], ev['rate']), (47, 118, 0.3983))
        self.assertEqual((ev['local'], ev['hosted']), ([19, 32], [28, 86]))
        self.assertEqual([a['misstated'] for a in s['expanded_annotator_plus_programmatic']], [43, 44, 41])
        # the six overstated spans are the four regularity and two significance rules
        over = {(c['expl_id'], c['span_index']) for c in cb['extra_catalog'] if c['verdict'] == 'overstated'}
        self.assertEqual(over, {('E03', 2), ('E03', 3), ('E04', 0), ('E09', 0), ('E10', 0), ('E16', 2)})
        self.assertEqual((PAPER/'claim-boundary.tex').read_text(), claim_boundary.tex(cb))

    def test_proxy_judge_strata(self):
        pj = self.pj
        self.assertEqual(pj['coverage']['items'], 330)
        self.assertEqual(pj['coverage']['answers'], 358)
        self.assertEqual(pj['quadrants']['G-3.1'], {'both': 86, 'judge_only': 142,
                                                     'proxy_only': 12, 'neither': 90})
        self.assertEqual(pj['proxy_components']['total_flagged'], 98)
        self.assertEqual(pj['proxy_components']['overstated_only'], 94)
        self.assertEqual(pj['proxy_components']['with_overstated'], 96)
        by_source = {r['stratum']: r for r in pj['strata']['source']}
        self.assertEqual((by_source['Prompt robustness']['G-3.1']['proxy'],
                          by_source['Prompt robustness']['G-3.1']['judge'],
                          by_source['Prompt robustness']['G-3.1']['judge_only']), (69, 115, 57))
        self.assertEqual((by_source['Mitigation']['G-3.1']['proxy'], by_source['Mitigation']['G-3.1']['judge']), (6, 33))
        self.assertEqual((by_source['Text evidence']['G-3.1']['proxy'], by_source['Text evidence']['G-3.1']['judge']), (10, 58))
        by_cit = {r['stratum']: r for r in pj['strata']['citations']}
        self.assertEqual((by_cit['6 citations']['G-3.1']['proxy'], by_cit['6 citations']['G-3.1']['judge'],
                          by_cit['>=7 citations']['G-3.1']['kappa']), (69, 145, 0.591))
        self.assertEqual(pj['judge_only']['modes'], {'value_or_range': 27, 'completeness': 10,
                                                     'quantifier': 37, 'other': 9,
                                                     'table_or_source': 27, 'comparison': 19,
                                                     'significance': 13})
        self.assertEqual(pj['syntax_gap']['quantifier_word'], {'non_proxy_items': 67, 'judge_flagged': 54, 'pct': 81})
        self.assertEqual((PAPER/'proxy-judge-strata.tex').read_text(), proxy_judge_strata.tex_strata(pj))
        self.assertEqual((PAPER/'proxy-judge-modes.tex').read_text(), proxy_judge_strata.tex_modes(pj))

    def test_boundary_of_added_value(self):
        ba = self.ba
        b = ba['boundary_summary']
        self.assertEqual((b['agreeing_free_choice_sel'], b['agreeing_free_choice_n'],
                          b['agreeing_free_choice_pct']), (405, 410, 98.8))
        self.assertEqual(b['conflict_departures']['sqlite_json'], [21, 27])
        self.assertEqual(b['conflict_departures']['i1_4ms'], [6, 30])
        self.assertEqual(b['conflict_departures']['sqlite_logs_docs'], [0, 28])
        self.assertTrue(b['departures_follow_non_table_source'])
        self.assertTrue(b['i1_departures_all_aone'])
        self.assertEqual(b['assigned_kept'], [89, 89])
        self.assertEqual(b['assigned_citations_worse'], [129, 139])
        self.assertEqual(b['sqlite_selector_test_blocks'], [7, 10])
        self.assertEqual(ba['kernel']['no_evidence']['sel'], 6)
        self.assertEqual(ba['kernel']['no_evidence']['models_nondefault_ge4'], 9)
        self.assertEqual(ba['sqlite']['models_following_runs'],
                         {'json': 5, 'logs': 2, 'logs_docs': 0, 'docs': 0, 'neutral': 3})
        self.assertEqual((PAPER/'success-boundary.tex').read_text(), boundary_analysis.tex(ba))

    def test_paper_quotes_the_new_numbers(self):
        results = (PAPER/'050-results.tex').read_text()
        appendix = (PAPER/'110-appendix.tex').read_text()
        self.assertIn('47/118', results)
        self.assertIn('app:boundary', results)
        self.assertIn('app:strata', results)
        self.assertIn('94 of the 98 proxy-flagged items', appendix)
        self.assertIn('96 include it', appendix)
        self.assertIn('app:boundary', appendix)
        self.assertIn('app:success', appendix)
        self.assertIn('405/410', appendix)
        self.assertIn('Claim-Boundary Taxonomy and Expanded-Set Audit', appendix)
        self.assertIn('Stratified Proxy--Judge Divergence', appendix)
        self.assertIn('Evidence-Regime Boundary of Added Value', appendix)


if __name__ == '__main__':
    unittest.main()
