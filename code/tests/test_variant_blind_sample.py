"""Checks for the 60-item blinded variant-explanation sample of the 358 proxy-scored answers (later filled by an LLM (Claude) check, not a human annotator).

The sample must be deterministic, stratified by perturbation family and automatic
proxy flag, blinded (no proxy or LLM-judge label in the annotator sheet), and its
scorer must compute Cohen's kappa against both the proxy and each LLM judge.
"""
import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT/'paper'
EVAL = ROOT/'code/evaluation'
sys.path.insert(0, str(EVAL))

import prepare_variant_blind_sample as vb  # noqa: E402


class VariantBlindSampleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items, cls.counts = vb.load_items(EVAL/'results')
        cls.judges = vb.load_judges(EVAL/'results')
        cls.rows, cls.key = vb.build(cls.items, cls.judges)

    def test_sample_is_60_and_stratified(self):
        self.assertEqual(len(self.rows), 60)
        self.assertEqual(len(self.key['items']), 60)
        self.assertEqual([r['item_id'] for r in self.rows], [f'V{i:02d}' for i in range(1, 61)])
        self.assertEqual(self.key['allocation']['by_source'],
                         {'mitigation': 15, 'nopref': 4, 'robustness': 26, 'text': 15})
        self.assertEqual(self.key['allocation']['by_source_proxy'], {
            'mitigation|clean': 14, 'mitigation|proxy': 1, 'nopref|clean': 2, 'nopref|proxy': 2,
            'robustness|clean': 13, 'robustness|proxy': 13, 'text|clean': 13, 'text|proxy': 2})
        self.assertEqual(sum(x['proxy_flag'] for x in self.key['items']), 18)
        self.assertEqual(len({x['item_id'] for x in self.key['items']}), 60)
        # judge coverage in the sample: Gemini-3.1 scores all 330 items, Gemini-3.5 292, Nemotrons 79-80
        cov = {j: sum(1 for x in self.key['items'] if x['judges'][j] is not None) for j in vb.JUDGES}
        self.assertEqual(cov, {'Gemini-3.1-Flash-Lite': 60, 'Gemini-3.5-Flash-Lite': 54,
                               'Nemotron-3.5-Lightning': 12, 'Nemotron-3-Nano-30B-A3B': 12})

    def test_annotator_sheet_is_blinded(self):
        csv_text = None
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/vb.SHEET_NAME
            vb.write_sheet(path, self.rows)
            csv_text = path.read_text(encoding='utf-8')
            with path.open(encoding='utf-8', newline='') as fh:
                rows = list(csv.DictReader(fh))
        self.assertEqual(list(rows[0].keys()), vb.SHEET_FIELDS)
        for r in rows:
            self.assertEqual(len(r['item_id']), 3)
            self.assertEqual(r['contains_misstatement'], '')
            self.assertEqual(r['misstatement_quote'], '')
            self.assertEqual(r['confidence'], '')
            self.assertEqual(r['note'], '')
            self.assertIn('task', r)
        for forbidden in ('proxy', 'Proxy', 'Gemini', 'Llama', 'Qwen', 'Nemotron', 'DeepSeek', 'Phi-4'):
            self.assertNotIn(forbidden, csv_text)
        # the key is the only place where source/model/proxy/judge labels live
        self.assertEqual(self.key['items'][0]['source'] in ('robustness', 'mitigation', 'text', 'nopref'), True)
        self.assertEqual(set(self.key['items'][0]['judges']), set(vb.JUDGES))

    def test_sheet_matches_key_and_is_deterministic(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp)/'a', Path(tmp)/'b'
            for d in (a, b):
                d.mkdir()
                rows, key = vb.build(self.items, self.judges)
                vb.write_sheet(d/vb.SHEET_NAME, rows)
                (d/vb.KEY_NAME).write_text(json.dumps(key, indent=2, ensure_ascii=False) + '\n')
            for name in (vb.SHEET_NAME, vb.KEY_NAME):
                self.assertEqual((a/name).read_bytes(), (b/name).read_bytes())
            self.assertEqual((a/vb.SHEET_NAME).read_bytes(),
                             (PAPER/'annotation-variant-blind'/vb.SHEET_NAME).read_bytes())
            self.assertEqual((a/vb.KEY_NAME).read_bytes(),
                             (PAPER/'annotation-variant-blind'/vb.KEY_NAME).read_bytes())
        for row, k in zip(self.rows, self.key['items']):
            self.assertEqual(row['item_id'], k['id'])
            import hashlib
            self.assertEqual(hashlib.sha256(row['explanation'].encode()).hexdigest(),
                             k['explanation_sha256'])
            self.assertEqual(k['item_id'], next(it['id'] for it in self.items if it['id'] == k['item_id']))

    def test_score_kappa_against_proxy_and_judges(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            key_path = tmp/vb.KEY_NAME
            key_path.write_text(json.dumps(self.key, indent=2, ensure_ascii=False) + '\n')
            # human labels = proxy flags -> kappa 1.0 against proxy
            rows = [dict(r) for r in self.rows]
            for r, k in zip(rows, self.key['items']):
                r['contains_misstatement'] = 'yes' if k['proxy_flag'] else 'no'
            sheet = tmp/'labeled.csv'
            vb.write_sheet(sheet, rows)
            res = vb.score(sheet, key_path)
            self.assertEqual(res['n_labeled'], 60)
            self.assertEqual(res['human_positive'], 18)
            self.assertEqual(res['comparisons']['proxy']['kappa'], 1.0)
            self.assertEqual(res['comparisons']['proxy']['confusion'],
                             {'tp': 18, 'fp': 0, 'fn': 0, 'tn': 42})
            self.assertEqual(res['comparisons']['Gemini-3.1-Flash-Lite']['n'], 60)
            self.assertEqual(res['comparisons']['Nemotron-3-Nano-30B-A3B']['n'], 12)
            # flip five labels -> kappa drops and confusion is consistent
            for r in rows[:5]:
                r['contains_misstatement'] = 'no' if r['contains_misstatement'] == 'yes' else 'yes'
            vb.write_sheet(sheet, rows)
            res2 = vb.score(sheet, key_path)
            c = res2['comparisons']['proxy']
            self.assertLess(c['kappa'], 1.0)
            self.assertEqual(sum(c['confusion'].values()), 60)
            self.assertEqual(c['confusion']['tp'] + c['confusion']['fn'], res2['human_positive'])
            # blank rows are unlabeled and excluded
            for r in rows[5:]:
                r['contains_misstatement'] = ''
            vb.write_sheet(sheet, rows)
            res3 = vb.score(sheet, key_path)
            self.assertEqual(res3['n_labeled'], 5)


if __name__ == '__main__':
    unittest.main()
