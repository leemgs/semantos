"""Checks for the R20 $0 open-weight 3B matched-deletion run (H3B) on the frozen
84-template reliance evidence family.

Every number is read from the committed records in results/reliance-run-local/
(3 models x 84 templates x 3 calls = 756 local calls; llama.cpp on two T4 GPUs)
and the summary derived from them; no model call was made and no label or
reading is created. The pre-registered pass rule (any model with Holm-adjusted
exact McNemar p < 0.05) is not met; the pre-registered hosted 3B arm remains
unexecuted.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT / 'paper'
EVAL = ROOT / 'code/evaluation'
RES = EVAL / 'results'
sys.path.insert(0, str(EVAL))

import conflict_common as rc  # noqa: E402
import conflict_tables as rt  # noqa: E402

MODELS = ('Llama-3.1-8B', 'Phi-4', 'Qwen2.5-7B')
EXPECT = {
    # estimable, cited_only, uncited_only, both, neither, delta, delta CI, exact McNemar p, Holm p
    'Llama-3.1-8B': (71, 0, 0, 0, 71, 0.0, [0.0, 0.0], 1.0, 1.0),
    'Phi-4': (12, 6, 0, 3, 3, 0.5, [0.25, 0.75], 0.03125, 0.09375),
    'Qwen2.5-7B': (1, 0, 0, 0, 1, 0.0, [0.0, 0.0], 1.0, 1.0),
}


class R20Reliance3BLocalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = RES / 'reliance-run-local'
        cls.s = json.loads((cls.d / 'summary.json').read_text())
        cls.meta = json.loads((cls.d / 'run_meta.json').read_text())
        cls.recs = {m: [json.loads(x) for x in (cls.d / m / 'records.jsonl').read_text().splitlines() if x.strip()]
                    for m in MODELS}

    def test_summary_matches_raw_records(self):
        self.assertEqual(self.s['models'], list(MODELS))
        for lab in MODELS:
            recs = self.recs[lab]
            self.assertEqual(len(recs), 84)
            self.assertEqual(sorted(r['template'] for r in recs), list(range(84)))
            self.assertTrue(all(r['full']['status'] == 'valid' for r in recs))
            rows = []
            for r in recs:
                if r['status'] != 'complete':
                    continue
                f = r['full']['answer']['config']
                rows.append((int(r['cited']['answer']['config'] != f), int(r['uncited']['answer']['config'] != f)))
            n = len(rows)
            a = sum(c == 1 and u == 0 for c, u in rows)
            b = sum(c == 0 and u == 1 for c, u in rows)
            both = sum(c == 1 and u == 1 for c, u in rows)
            neither = sum(c == 0 and u == 0 for c, u in rows)
            val = EXPECT[lab]
            self.assertEqual((n, a, b, both, neither), val[:5], lab)
            m = self.s['per_model'][lab]
            self.assertEqual((m['estimable'], m['cited_only'], m['uncited_only'], m['both'], m['neither']),
                             val[:5], lab)
            self.assertAlmostEqual(m['delta'], val[5], places=6)
            self.assertEqual(m['delta_ci95_bootstrap'], val[6])
            self.assertAlmostEqual(m['exact_two_sided_mcnemar_p'], val[7], places=8)
            self.assertAlmostEqual(m['p_holm'], val[8], places=8)
            self.assertAlmostEqual(m['exact_two_sided_mcnemar_p'],
                                   rc.exact_two_sided_mcnemar_p(a, b), places=8)
        self.assertEqual(sum(v['estimable'] for v in self.s['per_model'].values()), 84)
        self.assertEqual(self.s['pooled_descriptive'],
                         {'cited_only': 6, 'uncited_only': 0, 'both': 3, 'neither': 75,
                          'exact_two_sided_mcnemar_p': 0.03125})

    def test_preregistered_pass_rule_not_met(self):
        self.assertFalse(self.s['pass_holm_any'])
        self.assertEqual(self.s['pass_rule'], 'any model with Holm-adjusted exact McNemar p < 0.05')
        self.assertTrue(all(m['p_holm'] >= 0.05 for m in self.s['per_model'].values()))
        self.assertEqual(self.meta['note'],
                         '$0 open-weight 3-model substitute; NOT the pre-registered hosted 3-model 3B (still unexecuted)')

    def test_run_meta_and_checksums(self):
        tm = {t['label']: t for t in self.meta['timing']}
        self.assertEqual(set(tm), set(MODELS))
        self.assertTrue(all(t['rc'] == 0 and t['records'] == 84 for t in tm.values()))
        self.assertAlmostEqual(sum(t['run_s'] for t in tm.values()), 5821.7, places=1)
        self.assertEqual(self.meta['pin'], '3f1c0de12959775265b9addae6619361106802f1')
        for rel, digest in self.meta['patched_files_sha256'].items():
            self.assertEqual(rc.sha256_file(ROOT / rel), digest, rel)
        for line in (self.d / 'SHA256SUMS.txt').read_text().splitlines():
            if not line.strip():
                continue
            digest, rel = line.split()
            self.assertEqual(rc.sha256_file(self.d / rel), digest, rel)

    def test_paper_text_and_table_present(self):
        full = (PAPER / '110-appendix.tex').read_text()
        moved = (PAPER / 'appendix_moved/S10_second_host_conflict_reliance.tex').read_text()
        self.assertEqual((PAPER / 'reliance-3b-local.tex').read_text(), rt.threeb_local_tex(RES))
        self.assertIn(r'\label{tab:reliance-3b-local}', moved)
        self.assertIn(r'\input{reliance-3b-local.tex}', moved)
        self.assertIn(r'\emph{not} met', moved)
        self.assertIn('168 of 252 pairs (66.7\\%) are not estimable', moved)
        lines = full.splitlines()
        s = next(i for i, l in enumerate(lines) if l.startswith(r'\section{Second Host:'))
        e = next(i for i, l in enumerate(lines) if l.startswith(r'\section*{Headline Numbers'))
        self.assertEqual('\n'.join(lines[s:e]).rstrip('\n') + '\n', moved)
        guide = (PAPER / 'appendix_moved/guide.tex').read_text()
        self.assertIn(r'\def\@currentlabel{90}\label{tab:reliance-3b-local}', guide)
        self.assertIn('Tables~1--112 and V.1', guide)
        lim = (PAPER / '090-limitations.tex').read_text()
        self.assertIn(r'Table~\ref{tab:reliance-3b-local}', lim)
        self.assertIn('pre-registered hosted deletion run on the reliance evidence family remains unexecuted', lim)


if __name__ == '__main__':
    unittest.main()
