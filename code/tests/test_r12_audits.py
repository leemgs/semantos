"""Checks for the R12 strengthening audits.

All five scripts recompute from committed labels, records and summaries only
(no new model call, no new human label, no paid API): label-boundary
sensitivity across seven labelings, reliance minimum detectable effects, the
integrated regime x model-family comparison, the model-version table and the
pre-registration lock hash history.  The generated tables must match the
committed .tex files byte for byte.
"""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT / 'paper'
EVAL = ROOT / 'code/evaluation'
sys.path.insert(0, str(EVAL))

import label_boundary_sensitivity as lbs  # noqa: E402
import model_version_table as mvt  # noqa: E402
import prereg_lock_audit as pla  # noqa: E402
import regime_comparison as rc  # noqa: E402
import reliance_mde_audit as rma  # noqa: E402


class LabelBoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = lbs.evaluate(EVAL / 'results', PAPER)
        cls.rungs = cls.res['rungs']

    def test_counts_across_labelings(self):
        r = self.rungs
        self.assertEqual([r[k]['misstated'] for k in ('verified', 'annotator1', 'annotator2',
                                                       'annotator3', 'majority', 'strictest')],
                         [41, 37, 38, 35, 36, 22])
        self.assertEqual((self.res['expanded']['misstated'], self.res['expanded']['n']), (47, 118))

    def test_directions_and_moves(self):
        r = self.rungs
        self.assertEqual([r[k]['models_ge1_full'] for k in ('verified', 'majority', 'strictest')], [10, 10, 6])
        self.assertEqual([r[k]['judge_union_both'] for k in ('verified', 'majority', 'strictest')], [28, 28, 16])
        self.assertEqual((r['strictest']['gate_tp'], r['strictest']['gate_fp'], r['strictest']['gate_fn']),
                         (20, 19, 2))
        self.assertAlmostEqual(r['strictest']['gate_kappa'], 0.5151, places=4)
        self.assertEqual([round(100 * x, 1) for x in r['strictest']['wilson95']], [15.5, 32.0])
        self.assertEqual([r[k]['spearman_rho'] for k in ('verified', 'majority', 'strictest')],
                         [-0.784, -0.809, -0.594])

    def test_generated_tables_match_paper(self):
        with tempfile.TemporaryDirectory() as tmp:
            b = Path(tmp) / 'label-boundary.tex'
            f = Path(tmp) / 'label-boundary-full.tex'
            lbs.write_tex(self.res, b, f)
            self.assertEqual(b.read_text(), (PAPER / 'label-boundary.tex').read_text())
            self.assertEqual(f.read_text(), (PAPER / 'label-boundary-full.tex').read_text())


class RelianceMdeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.md = rma.evaluate(EVAL / 'results')
        cls.d = cls.md['designs']

    def test_realized_design_is_underpowered(self):
        d0 = self.d[0]
        self.assertEqual((d0['units'], d0['effective_n']), (5, 5.0))
        self.assertIsNone(d0['mde80_p01_0'])
        self.assertEqual(d0['power_obs_p01_0'], 0.0)
        self.assertEqual((self.d[1]['units'], self.d[1]['effective_n']), (24, 5.0))
        self.assertEqual(self.md['observed']['design_effect'], 4.8)
        self.assertEqual(self.md['observed']['min_attainable_two_sided_p_n5'], 0.0625)

    def test_mde_and_required_n(self):
        self.assertEqual((self.d[1]['mde80_p01_0'], self.d[1]['mde80_p01_10']), (0.31, 0.465))
        self.assertEqual((self.d[2]['mde80_p01_0'], self.d[2]['mde80_p01_10']), (0.54, 0.718))
        self.assertEqual((self.d[3]['mde80_p01_0'], self.d[3]['mde80_p01_10']), (0.093, 0.2))
        self.assertEqual((self.d[4]['units'], self.d[4]['mde80_p01_0'], self.d[4]['mde80_p01_10']),
                         (49, 0.157, 0.286))
        self.assertEqual(self.md['required_n_for_observed_effect'], {'p01_0': 37, 'p01_10': 79})
        self.assertEqual(self.md['family']['pilot_answers_citing_all_table_items'], 5)
        self.assertEqual(self.md['family']['est_if_rate'], 49)

    def test_generated_table_matches_paper(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'reliance-mde.tex'
            rma.write_tex(self.md, out)
            self.assertEqual(out.read_text(), (PAPER / 'reliance-mde.tex').read_text())


class RegimeComparisonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = rc.evaluate(EVAL / 'results')
        cls.chk = cls.res['checks']

    def test_rows_and_core_counts(self):
        self.assertEqual(len(self.res['body_rows']), 8)
        self.assertEqual(len(self.res['full_rows']), 30)
        k = self.chk['kernel_full']
        self.assertEqual((k['local']['n'], k['hosted']['n'], k['all']['n']), (20, 30, 50))
        self.assertEqual((k['local']['optimal'], k['hosted']['optimal'], k['all']['optimal']), (15, 30, 45))
        self.assertEqual((k['local']['one_sided'], k['hosted']['one_sided'], k['all']['one_sided']),
                         (20, 26, 46))
        self.assertEqual((k['all']['retrieval_chosen'], k['all']['retrieval_citations']), (252, 260))
        self.assertEqual((self.chk['sqlite_conflict']['n'], self.chk['sqlite_conflict']['one_sided']), (27, 23))

    def test_positive_regret_family(self):
        w = self.chk['w100']
        self.assertAlmostEqual(w['rho'], 21.562)
        self.assertEqual([round(x, 2) for x in w['bootstrap_ci95']], [17.96, 25.26])
        self.assertEqual(w['local_3a']['n'], 15)
        self.assertEqual(w['local_3a']['one_sided'], 15)
        self.assertEqual(w['kexaone']['n'], 5)
        self.assertEqual(w['kexaone']['one_sided'], 5)
        self.assertAlmostEqual(w['V_O_W'], 16.986)
        self.assertAlmostEqual(w['V_N_W'], 10.202)

    def test_generated_tables_match_paper(self):
        with tempfile.TemporaryDirectory() as tmp:
            b = Path(tmp) / 'regime-boundary.tex'
            f = Path(tmp) / 'regime-comparison.tex'
            rc.write_tex(self.res, b, f)
            self.assertEqual(f.read_text(), (PAPER / 'regime-comparison.tex').read_text())


class ModelVersionsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mv = mvt.evaluate(EVAL / 'results')

    def test_table_inventory(self):
        mv = self.mv
        self.assertEqual((len(mv['main']), len(mv['second_host']), len(mv['kexaone']),
                          len(mv['judges']), len(mv['crosscheck'])), (10, 3, 1, 8, 4))
        self.assertEqual([r['ident'] for r in mv['main'][4:]],
                         ['meta-llama/llama-3.3-70b-instruct', 'qwen/qwen3-235b-a22b-2507',
                          'deepseek/deepseek-v3.2', 'nvidia/nemotron-3-ultra-550b-a55b',
                          'google/gemini-3.8-flash', 'google/gemini-3.1-pro-preview'])
        self.assertEqual({r['date'] for r in mv['main']}, {'2026-09-26', '2026-09-27'})
        self.assertEqual({r['date'] for r in mv['second_host']}, {'2026-12-25'})
        self.assertEqual(mv['kexaone'][0]['date'], '2026-12-25')
        self.assertEqual({r['date'] for r in mv['crosscheck']}, {'2026-12-18'})

    def test_snapshots_and_revisions(self):
        mv = self.mv
        revs = [r['rev'] for r in mv['main'][4:]]
        self.assertEqual(revs.count('no snapshot exposed'), 5)
        self.assertTrue(any(x.startswith('fp ') for x in revs))
        self.assertEqual(len({r['rev'] for r in mv['judges']}), 8)
        self.assertTrue(all(len(r['rev']) == 40 for r in mv['judges']))

    def test_generated_table_matches_paper(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'model-versions.tex'
            mvt.write_tex(self.mv, out)
            self.assertEqual(out.read_text(), (PAPER / 'model-versions.tex').read_text())


class PreregLockTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rep = pla.evaluate(ROOT)

    def test_history_counts(self):
        v1, v2 = self.rep['versions']['v1'], self.rep['versions']['v2']
        self.assertEqual((v1['locked_entries'], v1['changed_before_renaming'],
                          v1['changed_after_renaming_only'], v1['current_mismatch_with_lock'],
                          v1['rule_changes']), (6, 4, 2, 6, 0))
        self.assertEqual((v2['locked_entries'], v2['changed_before_renaming'],
                          v2['current_mismatch_with_lock'], v2['rule_changes']), (2, 0, 2, 0))
        self.assertTrue(all(r['lock_matches'] and r['current_matches']
                            for r in v1['entries'] + v2['entries']))

    def test_lock_files_untouched(self):
        lock = pla.parse_lock(ROOT / 'paper/results/prereg_LOCK.sha256')
        self.assertEqual(lock['paper/results/prereg_protocol.md'],
                         'dba6c4cd26405c12fc723e43c176e419529fa67be80dda4f0edc873edc712055')
        self.assertEqual(len(lock), 6)
        v2 = pla.parse_lock(ROOT / 'paper/results/prereg_LOCK_v2.sha256')
        self.assertEqual(v2['code/evaluation/conflict_probe_v2.py'],
                         '4d7a340cf0165de19adc5e265f3a8ef5b98c5853d9cf22e1d7d96a261ce1d512')

    def test_generated_table_matches_paper(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'prereg-lock-note.tex'
            pla.write_tex(self.rep, out)
            self.assertEqual(out.read_text(), (PAPER / 'prereg-lock-note.tex').read_text())


if __name__ == '__main__':
    unittest.main()
