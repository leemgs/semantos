"""Checks for the repair versus abstain/flag-only gate mode evaluation
(gate_mode_evaluation.py)."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT / 'paper'
EVAL = ROOT / 'code/evaluation'
sys.path.insert(0, str(EVAL))

import gate_mode_evaluation as gme  # noqa: E402


class GateModeEvaluationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = gme.evaluate(EVAL / 'results', PAPER)

    def test_frozen_gate_unchanged(self):
        f = self.res['frozen']
        self.assertTrue(f['unchanged'])
        self.assertEqual(f['verifier_gate_sha256_before'], gme.FROZEN_VERIFIER_GATE_SHA256)
        self.assertEqual(f['verifier_gate_sha256_after'], gme.FROZEN_VERIFIER_GATE_SHA256)
        self.assertEqual(f['baseline_commit'], '21b6995')
        self.assertTrue(f['no_model_call'])

    def test_labelled_set_detection_and_abstain(self):
        s = self.res['sets']
        b = s['blind60']
        self.assertEqual(b['confusion'], {'tp': 30, 'fp': 3, 'fn': 0, 'tn': 27})
        self.assertEqual((b['abstain']['served'], b['abstain']['served_misstated']), (27, 0))
        self.assertEqual(b['abstain']['served_error_rate']['cp95'], [0.0, 0.1277])
        self.assertEqual(b['abstain']['served_error_rate']['cp_upper_95_one_sided'], 0.105)
        self.assertEqual((b['repair']['served'], b['repair']['repaired_clean'], b['repair']['blocked']),
                         (60, 33, 0))
        t1 = s['sqlite_taskb_first']
        self.assertEqual(t1['confusion'], {'tp': 14, 'fp': 1, 'fn': 0, 'tn': 12})
        self.assertEqual((t1['abstain']['served'], t1['abstain']['served_misstated']), (12, 0))
        self.assertEqual(t1['abstain']['served_error_rate']['cp95'], [0.0, 0.2646])
        t2 = s['sqlite_taskb_second']
        self.assertEqual(t2['confusion'], {'tp': 12, 'fp': 3, 'fn': 7, 'tn': 5})
        self.assertEqual((t2['abstain']['served'], t2['abstain']['served_misstated']), (12, 7))
        u = s['unseen38']
        self.assertEqual(u['confusion'], {'tp': 22, 'fp': 2, 'fn': 4, 'tn': 10})
        self.assertEqual((u['abstain']['served'], u['abstain']['served_misstated']), (14, 4))
        self.assertEqual(u['abstain']['served_error_rate']['cp95'], [0.0839, 0.581])
        self.assertEqual((u['repair']['served'], u['repair']['repaired_clean'], u['repair']['blocked']),
                         (36, 22, 2))
        f27 = s['full27_verified']
        self.assertEqual(f27['confusion'], {'tp': 25, 'fp': 0, 'fn': 0, 'tn': 2})
        st = s['stress432']
        self.assertEqual(st['confusion'], {'tp': 192, 'fp': 11, 'fn': 24, 'tn': 205})
        self.assertEqual((st['abstain']['served'], st['abstain']['served_misstated']), (229, 24))
        self.assertEqual((st['repair']['served'], st['repair']['repaired_clean'], st['repair']['blocked']),
                         (408, 179, 24))
        union = s['taskb27_union_rater']
        self.assertEqual(union['confusion'], {'tp': 14, 'fp': 1, 'fn': 7, 'tn': 5})
        self.assertEqual((union['abstain']['served'], union['abstain']['served_misstated']), (12, 7))

    def test_pooled_and_strict_variants(self):
        p = self.res['sets']['pooled_human_primary']
        self.assertEqual(p['n'], 125)
        self.assertEqual(p['confusion'], {'tp': 66, 'fp': 6, 'fn': 4, 'tn': 49})
        self.assertEqual((p['abstain']['served'], p['abstain']['served_misstated']), (53, 4))
        self.assertEqual(p['abstain']['served_error_rate']['cp95'], [0.0209, 0.1821])
        self.assertEqual((p['abstain']['withhold_incomplete']['served'],
                          p['abstain']['withhold_incomplete_and_citations']['served']), (38, 20))
        self.assertEqual((p['repair']['served'], p['repair']['blocked']), (123, 2))
        p2 = self.res['sets']['pooled_human_second']
        self.assertEqual((p2['abstain']['served'], p2['abstain']['served_misstated']), (53, 11))
        self.assertEqual(p2['abstain']['served_error_rate']['cp95'], [0.1084, 0.3411])
        # constructed stress benchmark: served violations are all the paraphrase family
        d = self.res['stress432_detail']
        self.assertEqual(d['fn_by_family'], {'comparison_paraphrase': 24})
        self.assertEqual((d['literal_grammar_served'], d['literal_grammar_served_misstated']), (205, 0))
        self.assertEqual(d['literal_grammar_served_error_rate']['cp95'], [0.0, 0.0178])

    def test_corpora_coverage(self):
        c = self.res['corpora']
        self.assertEqual((c['variants330']['n'], c['variants330']['flagged']), (330, 181))
        self.assertEqual((c['variants330']['abstain']['served'],
                          c['variants330']['abstain_withhold_incomplete']['served'],
                          c['variants330']['abstain_withhold_incomplete_and_citations']['served'],
                          c['variants330']['repair']['served']), (149, 77, 42, 328))
        self.assertEqual((c['heldout431']['n'], c['heldout431']['abstain']['served'],
                          c['heldout431']['repair']['served']), (431, 162, 424))
        self.assertEqual((c['unseen106']['n'], c['unseen106']['abstain']['served'],
                          c['unseen106']['repair']['served']), (106, 38, 104))
        self.assertEqual((c['main_audit113']['n'], c['main_audit113']['flagged'],
                          c['main_audit113']['abstain']['served']), (113, 78, 35))
        self.assertEqual((c['reasoning20']['n'], c['reasoning20']['abstain']['served'],
                          c['reasoning20']['repair']['served']), (20, 5, 20))
        u = c['unique_natural853']
        self.assertEqual((u['n'], u['flagged'], u['abstain']['served'],
                          u['abstain_withhold_incomplete']['served'],
                          u['abstain_withhold_incomplete_and_citations']['served'],
                          u['repair']['served'], u['repair']['blocked']),
                         (853, 512, 341, 202, 104, 845, 8))
        self.assertEqual((u['repair']['repaired_clean'], u['decision_unchanged']), (504, 853))

    def test_repair_human_evidence(self):
        rq = self.res['repair_quality']
        rd = rq['reader_eval']
        self.assertEqual(rd['prefer_repair_faithful']['k'], 16)
        self.assertEqual(rd['prefer_repair_faithful']['cp95'], [0.3718, 0.7554])
        issue = rd['repaired_has_awkward_or_false_claim']
        self.assertEqual((issue['k'], issue['n'], issue['rate']), (12, 28, 0.4286))
        self.assertEqual(issue['cp95'], [0.2446, 0.6282])
        self.assertEqual(rd['original_has_awkward_or_false_claim']['k'], 15)
        ca = rq['consistency_audit']
        self.assertEqual((ca['all_repaired_clean'], ca['all_residual'], ca['all_blocked']), (683, 0, 32))
        self.assertEqual(ca['all_residual_rate']['cp95'], [0.0, 0.0054])
        self.assertEqual((ca['human_labelled_negatives_flagged'], ca['human_labelled_negatives']),
                         (4, 39))
        w = self.res['worst_case']
        self.assertEqual(w['pooled_primary_served_error']['rate'], 0.0755)
        self.assertEqual(w['pooled_second_served_error']['rate'], 0.2075)
        self.assertEqual(w['taskb_union_rater_served_error']['rate'], 0.5833)

    def test_tables_match_regenerated(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'gate-modes.tex'
            gme.write_tex(self.res, out)
            self.assertEqual(out.read_text(), (PAPER / 'gate-modes.tex').read_text())
            deploy = out.with_name('gate-modes-deploy.tex')
            self.assertEqual(deploy.read_text(), (PAPER / 'gate-modes-deploy.tex').read_text())
            cor = Path(tmp) / 'gate-modes-corpus.tex'
            gme.write_corpus_tex(self.res, cor)
            self.assertEqual(cor.read_text(), (PAPER / 'gate-modes-corpus.tex').read_text())


if __name__ == '__main__':
    unittest.main()
