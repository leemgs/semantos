"""Checks for the dependence-aware claim-error-rate intervals (claim_rate_cis.py)."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT / 'paper'
EVAL = ROOT / 'code/evaluation'
sys.path.insert(0, str(EVAL))

import claim_rate_cis as crc  # noqa: E402


class ClaimRateCisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = crc.evaluate(EVAL / 'results', PAPER)

    def test_counts(self):
        s97 = self.res['sets']['n97']
        self.assertEqual((s97['verified']['k'], s97['verified']['n']), (41, 97))
        self.assertEqual([s97[k]['k'] for k in ('annotator2', 'annotator3', 'annotator4')], [37, 38, 35])
        s118 = self.res['sets']['n118']
        self.assertEqual((s118['verified']['k'], s118['verified']['n']), (47, 118))
        self.assertEqual([s118[k]['k'] for k in ('annotator2', 'annotator3', 'annotator4')], [43, 44, 41])
        d = self.res['distinct_model_claim']
        self.assertEqual((d['k'], d['n'], d['rate']), (25, 67, 0.3731))
        self.assertEqual(self.res['provenance']['extra_verdicts'], {'supported': 15, 'overstated': 6})

    def test_verified_intervals(self):
        v = self.res['sets']['n97']['verified']
        self.assertEqual(v['rate'], 0.4227)
        self.assertEqual(v['wilson95'], [0.4227, 0.329166, 0.522085])
        self.assertEqual(v['cp95'], [0.323, 0.5272])
        m = v['clusters']['model']
        self.assertEqual(m['g'], 10)
        self.assertEqual(m['cr1']['ci95'], [0.3313, 0.514])
        self.assertEqual(m['bootstrap']['ci95'], [0.3367, 0.5213])
        self.assertEqual(m['cr1']['deff'], 0.8634)
        e = v['clusters']['explanation']
        self.assertEqual(e['g'], 26)
        self.assertEqual(e['cr1']['ci95'], [0.3346, 0.5108])
        self.assertEqual(e['bootstrap']['ci95'], [0.3385, 0.5352])
        self.assertIn('sentence', v['clusters'])

    def test_annotator_and_expanded_intervals(self):
        a4 = self.res['sets']['n97']['annotator4']
        self.assertEqual((a4['k'], a4['rate']), (35, 0.3608))
        self.assertEqual(a4['clusters']['model']['cr1']['ci95'], [0.2461, 0.4755])
        self.assertEqual(a4['clusters']['model']['bootstrap']['ci95'], [0.2727, 0.5])
        e = self.res['sets']['n118']['verified']
        self.assertEqual((e['k'], e['n'], e['rate']), (47, 118, 0.3983))
        self.assertEqual(e['wilson95'], [0.3983, 0.314527, 0.488496])
        self.assertEqual(e['cp95'], [0.3093, 0.4925])
        self.assertEqual(e['clusters']['model']['cr1']['ci95'], [0.2751, 0.5215])
        self.assertEqual(e['clusters']['model']['bootstrap']['ci95'], [0.2931, 0.537])
        self.assertEqual(e['clusters']['model']['cr1']['deff'], 1.9458)
        self.assertEqual(e['clusters']['explanation']['bootstrap']['ci95'], [0.2991, 0.5517])

    def test_full_context_77_labelings(self):
        s77 = self.res['sets']['n77_full']
        self.assertEqual([s77[k]['k'] for k in ('verified', 'annotator2', 'annotator3', 'annotator4',
                                                'majority', 'strictest')], [32, 30, 30, 26, 27, 15])
        for k in ('verified', 'annotator2', 'annotator3', 'annotator4', 'majority', 'strictest'):
            self.assertEqual(s77[k]['n'], 77)
        self.assertEqual([s77[k]['models_ge1_full'] for k in ('verified', 'majority', 'strictest')], [10, 10, 6])
        v = s77['verified']
        self.assertEqual(v['rate'], 0.4156)
        self.assertEqual([round(100 * x, 1) for x in v['wilson95'][1:]], [31.2, 52.7])
        self.assertAlmostEqual(v['clusters']['model']['cr1']['ci95'][0], 0.3125, places=4)
        self.assertAlmostEqual(s77['strictest']['rate'], 0.1948, places=4)

    def test_table_matches_regenerated(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'claim-rate-ci.tex'
            crc.write_tex(self.res, out)
            self.assertEqual(out.read_text(), (PAPER / 'claim-rate-ci.tex').read_text())
            out77 = Path(tmp) / 'label-boundary-full-context.tex'
            crc.write_full_context_tex(self.res, out77)
            self.assertEqual(out77.read_text(), (PAPER / 'label-boundary-full-context.tex').read_text())


if __name__ == '__main__':
    unittest.main()
