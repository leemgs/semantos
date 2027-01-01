"""Checks for the Round-3 human blind annotation results (taskA, taskB, further claim labels).

The returned sheets live in paper/annotation-round3/ (Task A claims, Task B
SQLite readings) and paper/fourth-annotator-labels.csv (the further blind
annotator on the same 97-claim sheet). The computed summary is
code/evaluation/results/model-audit-summary/blind-round3.json and the claim
agreement records are in claim-audit.json. These tests recompute every quoted
metric from the returned files and check that the paper text quotes the same
numbers.
"""
import collections
import csv
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT/'paper'
EVAL = ROOT/'code/evaluation'
sys.path.insert(0, str(EVAL))
import claim_review_agreement as cra  # noqa: E402
import blind_round3 as b3  # noqa: E402


class AnnotationRound3Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.audit = json.loads((EVAL/'results/model-audit-summary/claim-audit.json').read_text())
        cls.r3 = json.loads((EVAL/'results/model-audit-summary/blind-round3.json').read_text())
        cls.verified = [c['verdict'] for c in cls.audit['claims']]

    def read_csv(self, path):
        return list(csv.DictReader(open(path, encoding='utf-8-sig')))

    def test_returned_sheets_are_complete(self):
        task_a = self.read_csv(PAPER/'annotation-round3/taskA-claims.csv')
        task_b = self.read_csv(PAPER/'annotation-round3/taskB-sqlite.csv')
        adjudication = self.read_csv(PAPER/'annotation-round3/taskA-adjudication.csv')
        fourth = self.read_csv(PAPER/'fourth-annotator-labels.csv')
        self.assertEqual(len(task_a), 119)
        self.assertEqual(len(adjudication), 119)
        self.assertTrue(all(r['span'].strip() for r in task_a))
        self.assertEqual(len(task_b), 27)
        for r in task_b:
            self.assertIn(r['contains_misstatement'].strip().lower(), ('yes', 'no'))
            self.assertIn(r['misreports_training_table'].strip().lower(), ('yes', 'no'))
        self.assertEqual(len(fourth), 97)
        self.assertTrue(all(r['second_label'].strip().lower() in cra.LABELS for r in fourth))
        # the adjudication covers each returned span exactly once and in order
        by_e = collections.defaultdict(list)
        for r in task_a:
            by_e[r['expl_id']].append(r['span'])
        seen = set()
        for r in adjudication:
            key = (r['expl_id'], int(r['span_index']))
            self.assertNotIn(key, seen)
            seen.add(key)
            self.assertEqual(by_e[r['expl_id']][key[1]], r['span'])
            self.assertIn(r['category'], ('match', 'fragment', 'extra', 'nonclaim'))

    def test_task_a_metrics(self):
        ta = self.r3['taskA']
        adj = ta['adjudicated']
        self.assertEqual((ta['explanations'], ta['audited_claims'], ta['annotator_spans'], ta['matched']),
                         (27, 77, 119, 71))
        self.assertEqual((ta['recall'], ta['precision']), (0.922, 0.597))
        self.assertEqual(adj['categories'], {'match': 82, 'extra': 21, 'fragment': 11, 'nonclaim': 5})
        self.assertEqual((adj['audited_claims_covered'], adj['audited_claims_missing']), (77, []))
        self.assertEqual((adj['recall'], adj['match_precision']), (1.0, 0.6891))
        self.assertEqual((adj['explanations_with_a_matched_claim'], adj['explanations_with_only_audited_spans'],
                          adj['explanations_with_an_extra_claim'], adj['explanations_with_a_non_claim']),
                         (27, 6, 15, 5))
        # every adjudicated claim index is one of the full-context audited claims
        full = {i for i, c in enumerate(self.audit['claims']) if c['variant'] == 'full'}
        self.assertEqual(len(full), 77)
        adjudication = self.read_csv(PAPER/'annotation-round3/taskA-adjudication.csv')
        covered = {int(x) for r in adjudication for x in r['claims'].split(';') if x.strip()}
        self.assertEqual(covered, full)

    def test_task_b_metrics_and_confusion(self):
        tb = self.r3['taskB']
        rows = self.read_csv(PAPER/'annotation-round3/taskB-sqlite.csv')
        key = {k['id']: (k['model'], int(k['seed'])) for k in json.loads((PAPER/'annotation-round3/taskB-key.json').read_text())}
        read = {(r['model'], int(r['seed'])): r for r in self.read_csv(EVAL/'results/domain-sqlite/explanations-read.csv')}
        yes = lambda v: v.strip().lower() in ('yes', 'y', '1', 'true')
        a_mis = [yes(r['contains_misstatement']) for r in rows]
        b_mis = [read[key[r['id']]]['reading_issue'] != 'none found' for r in rows]
        a_tab = [yes(r['misreports_training_table']) for r in rows]
        b_tab = ['table' in read[key[r['id']]]['reading_issue'] for r in rows]
        self.assertEqual((sum(a_mis), sum(b_mis)), (14, 13))
        self.assertEqual((sum(a_tab), sum(b_tab)), (9, 9))
        agree = sum(x == y for x, y in zip(a_mis, b_mis))
        self.assertEqual((agree, round(agree/27, 3), round(cra.cohen_kappa(a_mis, b_mis)[1], 3)), (26, 0.963, 0.926))
        self.assertEqual(tb['misstatement']['confusion'], {'tp': 13, 'fp': 1, 'fn': 0, 'tn': 13})
        self.assertEqual((tb['training_table']['agreement_count'], tb['training_table']['kappa']), (27, 1.0))
        self.assertEqual(tb['training_table']['confusion'], {'tp': 9, 'fp': 0, 'fn': 0, 'tn': 18})
        self.assertEqual(tb['by_choice']['sync_normal_wal']['annotator_misstatement_yes'], 14)
        self.assertEqual(tb['by_choice']['sync_off_wal']['annotator_misstatement_yes'], 0)
        # confirm the one disagreement is S06 (Qwen3-235B seed 4088)
        diff = [r['id'] for r, x, y in zip(rows, a_mis, b_mis) if x != y]
        self.assertEqual(diff, ['S06'])

    def test_fourth_annotator_agreement_and_panel(self):
        lab = cra.read_annotator(PAPER/'fourth-annotator-labels.csv', 97)
        agree = sum(a == b for a, b in zip(self.verified, lab))
        po, k7 = cra.cohen_kappa(self.verified, lab)
        vb = [x in cra.MISSTATED for x in self.verified]
        lb = [x in cra.MISSTATED for x in lab]
        pb, kb = cra.cohen_kappa(vb, lb)
        self.assertEqual((agree, round(po, 4), round(k7, 3)), (90, 0.9278, 0.885))
        self.assertEqual((round(pb, 4), round(kb, 3)), (0.9381, 0.871))
        self.assertEqual(sum(lb), 35)
        rec = self.audit['fourth_annotator']
        self.assertEqual((rec['agree_7_count'], rec['agree_binary_count']), (90, 91))
        self.assertEqual(rec['confusion_binary'], {'tp': 35, 'fp': 0, 'fn': 6, 'tn': 56})
        self.assertEqual(rec['confusion_7']['counts']['overstated']['correct'], 5)
        self.assertEqual(rec['confusion_7']['counts']['correct']['correct'], 51)
        # three-annotator panel with the verified labels
        annot = [cra.read_annotator(PAPER/f, 97) for f in
                 ('second-annotator-labels.csv', 'third-annotator-labels.csv', 'fourth-annotator-labels.csv')]
        items = list(zip(self.verified, *annot))
        f7 = round(cra.fleiss_kappa(items), 4)
        fb = round(cra.fleiss_kappa([[x in cra.MISSTATED for x in it] for it in items]), 4)
        panel = self.audit['annotator_panel']
        self.assertEqual((f7, fb), (0.8595, 0.8301))
        self.assertEqual((panel['fleiss_kappa_7'], panel['fleiss_kappa_binary']), (0.8595, 0.8301))
        self.assertEqual((panel['strict_majority_items'], panel['majority_equals_verified']), (91, 91))
        self.assertEqual((panel['tied_items'], panel['tied_items_including_verified']), (6, 6))
        self.assertEqual(sum(x in cra.MISSTATED for x in annot[2]), 35)

    def test_paper_quotes_the_same_numbers(self):
        protocol = (PAPER/'040-protocol.tex').read_text()
        results = (PAPER/'050-results.tex').read_text()
        appendix = (PAPER/'110-appendix.tex').read_text()
        limitations = (PAPER/'090-limitations.tex').read_text()
        ethics = (PAPER/'085-ethics.tex').read_text()
        for needle in ('Three blind non-author annotators ($\\kappa=0.92$, $0.86$, $0.89$ vs.\\ verified)',
                       'their majority (36/97) is co-primary'):
            self.assertIn(needle, protocol)
        for needle in ('$\\kappa=0.914$', '$\\kappa=0.808$', '$\\kappa=0.871$'):
            self.assertIn(needle, appendix)
        for needle in ('37, 38 or 35 of 97',
                       'Task B agreement is 26/27 ($\\kappa=0.93$) with the blind non-author annotator',
                       '17/27 ($\\kappa=0.22$) with the author reading'):
            self.assertIn(needle, results)
        for needle in ('$\\kappa=0.885$', '$\\kappa=0.871$', '$\\kappa=0.926$', '$\\kappa=1.00$',
                       '92.2\\%', '59.7\\%', '77/77', '82 of 119', '68.9\\%', '26 of 27', '96.3\\%',
                       '0.859', '0.830', '37, 38 and 35'):
            self.assertIn(needle, appendix)
        for needle in ('app:boundary', 'app:variantblind', 'app:crosscheck', 'app:prompt'):
            self.assertIn(needle, limitations)
        for needle in ('all 77 audited claims', '26 of 27'):
            self.assertIn(needle, appendix)
        self.assertNotIn('without blind annotators', limitations)
        self.assertNotIn('extraction step had no independent check', appendix)
        self.assertIn('a further blind annotator later completed the same claim sheet', ethics)

    def test_limitations_introduces_no_numeric_results(self):
        """ARR 2.c: Limitations may interpret, but must not introduce numbers (R5 pass)."""
        lim = (PAPER / '090-limitations.tex').read_text()
        txt = re.sub(r'\\(?:ref|label)\{[^}]*\}', '', lim)
        for allowed in ('Phi-4', 'Qwen2.5-14B', 'bf16/8-bit', '4-bit', 'SHA-256',
                        '$\\varepsilon>0$', '$\\rho>0$', 'temperature~0'):
            txt = txt.replace(allowed, '')
        self.assertIsNone(re.search(r'\d', txt), 'digit left in Limitations: ' + repr(re.findall(r'.{20}\d.{20}', txt)[:5]))
        self.assertNotIn('\\%', lim)
        self.assertNotIn('\\kappa', lim)
        # strengthened: no word-form result quantities that are absent from the main text
        for phrase in ('about half', 'bare majority', 'substantial share', 'large share',
                       'no residual numeric', 'no longer changes', 'preferred the repair',
                       'all but one', 'half of the models'):
            self.assertNotIn(phrase, lim.lower(), f'Limitations repeats a result as words: {phrase!r}')
        self.assertIsNone(re.search(r'\b(half|majority)\b', lim, re.I),
                          'word-form result quantity left in Limitations')
        # R29: no appendix-only duration or table-range numbers in Limitations
        self.assertNotIn('forty-two', lim)
        self.assertNotIn('tab:gate-heldout', lim)
        self.assertNotIn('tab:gate-modes-corpus', lim)

    def test_control_choice_reconstruction_footnote(self):
        """35 of 41 misstated claims accompany a control choice; the six exceptions are named."""
        import failure_taxonomy as ft
        res = EVAL / 'results'
        audit = json.loads((res / 'model-audit-summary/claim-audit.json').read_text())
        choice = ft.choices_by_model_variant(res)
        mis = [c for c in audit['claims'] if c['verdict'] in ft.MISSTATED]
        non = collections.Counter((c['model'], c['variant'], choice[(c['model'], c['variant'])])
                                  for c in mis if choice[(c['model'], c['variant'])] != ft.CONTROL)
        self.assertEqual(len(mis), 41)
        self.assertEqual(len(mis) - sum(non.values()), 35)
        self.assertEqual(dict(non), {('Llama-3.1-8B', 'full', 's50000_aone'): 2,
                                     ('Llama-3.1-8B', 'no_graph', 's50000_aone'): 1,
                                     ('Llama-3.1-8B', 'no_retrieval', 's50000_aone'): 1,
                                     ('Llama-3.1-8B', 'delete_cited', 's1000000_aall'): 1,
                                     ('Phi-4', 'delete_cited', 's50000_aone'): 1})
        body = (PAPER / '050-results.tex').read_text()
        appendix = (PAPER / '110-appendix.tex').read_text()
        for t in ('35 of 41 accompany a control choice', 'five Llama-3.1-8B claims',
                  'one Phi-4 cited-deletion claim', 'switching to \\texttt{s50000\\_aone}'):
            self.assertIn(t, body)
        # Table 3 note states the prior exclusion; probe bound and McNemar label are explicit
        self.assertIn('the one partly wrong claim and the four unsupported prior claims are not counted', body)
        self.assertIn('exact two-sided McNemar $p=0.25$', appendix)
        self.assertIn('$p=0.0625$', appendix)
        self.assertIn('$p=0.50$', appendix)
        self.assertIn('\\rho=7.48\\%', body)
        self.assertNotIn('\\rho=7.5\\%', body)
        self.assertIn('7.48\\%', appendix)


if __name__ == '__main__':
    unittest.main()
