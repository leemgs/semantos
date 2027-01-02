"""Checks for the R8 external out-of-distribution validation (Appendix AF).

Pins the numbers the body clause, Appendix AF and Tables 109--112 quote:
RAGTruth (17,790 responses, 14,289 spans) response-level detection (numeric
gate 59.0% precision at 30.6% flags against a 43.1% base; frozen strict tier-1
44.9% at 0.76% flags), continuous scores (coverage AUROC 0.788; cue counts at
chance), span-level coverage and annotator source quotes (5,066/5,324 = 95.2%
of Evident Conflict spans quote the contradicting source text), and SciFact
(1,109 labelled claims: strict tier-1 fires on 1 claim; extended comparative
family 30.6% vs 21.4% CONTRADICT; coverage AUROC 0.849 for NEI; 416/1,109
claims cite abstracts without evidence).  The committed derived tables are
summary features of the two public corpora; no new label, call or observation
is created here.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EVAL = ROOT / 'code/evaluation'
sys.path.insert(0, str(EVAL))

import external_ragtruth_scifact_r8 as er8  # noqa: E402

RES = EVAL / 'results' / 'external-r8'
PAPER = ROOT / 'paper'


class ExternalR8Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = er8.evaluate()
        cls.committed = json.loads((RES / 'external-r8.json').read_text())
        cls.r = cls.d['ragtruth']
        cls.s = cls.d['scifact']

    def test_evaluate_matches_committed_json(self):
        self.assertEqual(self.d, self.committed)

    def test_derived_tables_rows_and_provenance(self):
        prov = self.d['provenance']
        self.assertEqual(prov['ragtruth']['license'], 'MIT')
        self.assertEqual(prov['ragtruth']['github_commit'],
                         'c103204b9ce28d6bbad859304bf30de72b8ed8fe')
        self.assertEqual(prov['ragtruth']['source_files']['response.jsonl']['rows'], 17790)
        self.assertEqual(prov['ragtruth']['source_files']['source_info.jsonl']['rows'], 2965)
        self.assertEqual(prov['scifact']['license'], 'CC BY-NC 2.0')
        self.assertEqual(prov['scifact']['tar_sha256'],
                         '11c621288d41ac144d29b13b0f8503b3820b7d6e8b1f6ff24dff335c196d76be')
        dt = prov['derived_tables']
        self.assertEqual(dt['ragtruth-response-derived.csv']['rows'], 17790)
        self.assertEqual(dt['ragtruth-span-derived.csv']['rows'], 14289)
        self.assertEqual(dt['scifact-claim-derived.csv']['rows'], 1109)
        for name, meta in dt.items():
            path = RES / name
            self.assertEqual(meta['bytes'], path.stat().st_size)
            self.assertEqual(meta['sha256'], er8.sha256_file(path))

    def test_ragtruth_corpus_and_detectors(self):
        c = self.r['corpus']
        self.assertEqual((c['responses'], c['sources'], c['spans_total']),
                         (17790, 2965, 14289))
        self.assertEqual(c['splits'], {'test': 2700, 'train': 15090})
        self.assertEqual(c['tasks'], {'Data2txt': 6198, 'QA': 5934, 'Summary': 5658})
        self.assertEqual(c['responses_with_any_label'], 7664)
        self.assertEqual(c['responses_clean'], 10126)
        self.assertEqual(c['spans_by_type'], {
            'Evident Baseless Info': 6237, 'Evident Conflict': 5324,
            'Subtle Baseless Info': 2527, 'Subtle Conflict': 201})
        br = self.r['response_level']['base_rates']
        self.assertEqual(br['any_hallucination']['rate'], 0.4308)
        self.assertEqual(br['any_conflict']['rate'], 0.2169)
        det = self.r['response_level']['detectors']
        ng = det['numeric_mismatch_gate']['any_hallucination']
        self.assertEqual((ng['flagged'], ng['tp'], ng['precision'], ng['recall'],
                          ng['f1'], ng['odds_ratio']),
                         (5444, 3209, 0.5895, 0.4187, 0.4896, 2.543))
        self.assertEqual(ng['precision_cp95'], [0.5763, 0.6026])
        self.assertEqual(ng['fisher_p'], float(f'{2.135e-176:.3e}'))
        t1 = det['strict_tier1']['any_hallucination']
        self.assertEqual((t1['flagged'], t1['precision'], t1['recall'],
                          t1['fisher_p']), (136, 0.4485, 0.008, 0.7282))
        sr = det['strict_rank']['any_hallucination']
        self.assertEqual((sr['flagged'], sr['precision'], sr['odds_ratio']),
                         (1314, 0.4011, 0.876))
        self.assertEqual(det['ext_comparative']['any_hallucination']['precision'], 0.4264)
        self.assertEqual(det['ext_universal']['any_hallucination']['precision'], 0.4158)
        ln = det['length_above_median']['any_hallucination']
        self.assertEqual((ln['precision'], ln['recall'], ln['f1']), (0.5444, 0.6268, 0.5827))
        tst = self.r['response_level']['detectors_test_split_any']['numeric_mismatch_gate']['any_hallucination']
        self.assertEqual((tst['flagged'], tst['precision'], tst['recall']),
                         (718, 0.5209, 0.3966))

    def test_ragtruth_continuous_and_spans(self):
        cont = self.r['response_level']['continuous_scores']
        cov = cont['one_minus_lexical_coverage']['any_hallucination']
        self.assertEqual((cov['auroc'], cov['ap'], cov['base_rate']),
                         (0.7884, 0.7262, 0.4308))
        self.assertEqual(cov['auroc_boot95'], [0.7825, 0.7948])
        self.assertEqual(cont['one_minus_lexical_coverage']
                         ['any_hallucination_test_split']['auroc'], 0.809)
        self.assertEqual(cont['word_count']['any_hallucination']['auroc'], 0.6499)
        self.assertEqual(cont['numeral_count']['any_hallucination']['auroc'], 0.5393)
        self.assertEqual(cont['unmatched_numeral_count']['any_hallucination']['auroc'], 0.5982)
        self.assertAlmostEqual(cont['strict_cue_count']['any_hallucination']['auroc'],
                               0.4986, places=4)
        self.assertAlmostEqual(cont['ext_comparative_count']['any_hallucination']['auroc'],
                               0.4973, places=4)
        sp = self.r['span_level']['by_type']
        ec = sp['Evident Conflict']
        self.assertEqual((ec['spans'], ec['spans_with_numeral'],
                          ec['numeric_witness_catch'], ec['mean_coverage'],
                          ec['meta_quotes_original'], ec['meta_quotes_original_share']),
                         (5324, 1269, 745, 0.5011, 5066, 0.9515))
        self.assertEqual(sp['Evident Baseless Info']['mean_coverage'], 0.3009)
        self.assertEqual(sp['Subtle Baseless Info']['mean_coverage'], 0.2509)
        self.assertEqual(self.r['span_level']
                         ['coverage_auroc_conflict_any_vs_baseless_any']['auroc'], 0.6782)
        self.assertEqual(self.r['witness_bridge']['responses_with_evident_conflict'], 3713)

    def test_scifact(self):
        c = self.s['corpus']
        self.assertEqual((c['labelled_claims'], c['corpus_abstracts']),
                         (1109, 5183))
        self.assertEqual(c['labels'], {'SUPPORT': 456, 'CONTRADICT': 237, 'NEI': 416})
        cs = self.s['citation_structure']
        self.assertEqual((cs['cited_claim_abstract_pairs'], cs['expert_evidence_pairs'],
                          cs['cited_without_expert_evidence_pairs'],
                          cs['nei_claims_citing_at_least_one_abstract']),
                         (1258, 773, 485, 416))
        det = self.s['detectors']
        t1 = det['strict_tier1']['contradict']
        self.assertEqual((t1['flagged'], t1['precision'], t1['recall']),
                         (1, 1.0, 0.0042))
        ec = det['ext_comparative']['contradict']
        self.assertEqual((ec['flagged'], ec['precision'], ec['recall'],
                          ec['odds_ratio']), (307, 0.3062, 0.3966, 2.034))
        self.assertEqual(ec['precision_cp95'], [0.2551, 0.3611])
        self.assertEqual(ec['fisher_p'], float(f'{6.076e-6:.3e}'))
        ece = det['ext_comparative']['contradict_among_evidenced']
        self.assertEqual((ece['flagged'], ece['precision']), (202, 0.4653))
        nc = det['numeric_claim']
        self.assertEqual((nc['contradict']['precision'], nc['contradict']['odds_ratio'],
                          nc['nei']['precision'], nc['nei']['odds_ratio']),
                         (0.1711, 0.641, 0.4189, 1.371))
        cont = self.s['continuous_scores']
        nei = cont['one_minus_lexical_coverage']['nei']
        self.assertEqual((nei['auroc'], nei['ap'], nei['base_rate']),
                         (0.8487, 0.7726, 0.3751))
        self.assertEqual(nei['auroc_boot95'], [0.8234, 0.872])
        self.assertEqual(cont['one_minus_lexical_coverage']
                         ['contradict_among_evidenced']['auroc'], 0.5374)
        cov = self.s['lexical_coverage_by_label']
        self.assertEqual((cov['SUPPORT']['mean_coverage'],
                          cov['CONTRADICT']['mean_coverage'],
                          cov['NEI']['mean_coverage']),
                         (0.6288, 0.6026, 0.3169))

    def test_primary_tests_holm(self):
        pt = self.d['primary_tests']
        self.assertEqual(len(pt['raw_p']), 8)
        self.assertTrue(all(pt['holm_rejected_at_0.05'].values()))
        self.assertEqual(max(pt['holm_adjusted_p'].values()), 0.04176)
        self.assertEqual(pt['raw_p']['scifact_numeric_claim_vs_nei'], 0.01392)
        self.assertEqual(pt['raw_p']['scifact_ext_comparative_vs_contradict'],
                         float(f'{6.076e-6:.3e}'))

    def test_paper_text_appendix_guide(self):
        body = (PAPER / '050-results.tex').read_text()
        app = (PAPER / '110-appendix.tex').read_text()
        guide = (PAPER / 'appendix_moved/guide.tex').read_text()
        moved = (PAPER / 'appendix_moved/appendix_moved.tex').read_text()
        bib = (PAPER / 'reference-data.bib').read_text()
        self.assertIn('On two external corpora the numeric and coverage checks '
                      'transport (AUROC 0.788--0.849)', body)
        self.assertIn('Appendix~\\ref{app:r8}', body)
        for t in ('External Out-of-Distribution Validation on RAGTruth and SciFact (Appendix AF)',
                  '\\label{app:r8}', '\\label{tab:r8-corpora}',
                  '\\label{tab:r8-ragtruth}', '\\label{tab:r8-ragtruth-scores}',
                  '\\label{tab:r8-scifact}', '95.2\\%', '0.849',
                  '745/5,324', '1/1,109', '\\cite{Niu2024RAGTruth}',
                  '\\cite{Wadden2020SciFact}'):
            self.assertIn(t, app)
        self.assertIn('AF & External Out-of-Distribution Validation on RAGTruth and SciFact', guide)
        self.assertIn('Tables~1--112 and V.1--V.2', guide)
        self.assertIn('Tables~1--112 and V.1--V.2', moved)
        self.assertIn('@inproceedings{Wadden2020SciFact,', bib)
        self.assertEqual(bib, (PAPER / 'appendix_moved/reference-data.bib').read_text())


if __name__ == '__main__':
    unittest.main()
