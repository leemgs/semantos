"""Checks for the main-audit call accounting (call_accounting.py).

The main audit's 250 calls and 249 schema-valid answers are recomputed from the
saved records of the ten model directories; the paper table must match the
regenerated one. Model-level paired exact tests of the SQLite evidence-format
effect (evidence_format.py) are checked from the same records.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT / 'paper'
EVAL = ROOT / 'code/evaluation'
sys.path.insert(0, str(EVAL))

import call_accounting as ca  # noqa: E402
import evidence_format as ef  # noqa: E402


class CallAccountingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = ca.summarise(ca.count(EVAL / 'results'))
        cls.rows = cls.out['rows']

    def test_totals(self):
        t = self.out['totals']
        self.assertEqual((t['calls'], t['valid'], t['local_calls'], t['hosted_calls']), (250, 249, 100, 150))

    def test_rows(self):
        r = self.rows
        self.assertEqual([r[k]['calls'] for k in ('full', 'no_graph', 'no_retrieval', 'model_only')], [50, 50, 50, 50])
        self.assertEqual([r[k]['valid'] for k in ('full', 'no_graph', 'no_retrieval', 'model_only')], [50, 50, 50, 50])
        self.assertEqual((r['delete_cited']['calls'], r['delete_cited']['valid'],
                          r['delete_uncited']['calls'], r['delete_uncited']['valid']), (25, 24, 25, 25))
        self.assertEqual((r['delete_cited']['local_calls'], r['delete_cited']['hosted_calls']), (10, 15))
        self.assertEqual(self.out['deletion_models'],
                         {'local': ['llama3.1-8b', 'phi-4'],
                          'hosted': ['api-llama3.3-70b', 'api-qwen3-235b', 'api-nemotron3-ultra-550b']})

    def test_tex_matches_paper(self):
        self.assertEqual(ca.tex(self.out), (PAPER / 'call-accounting.tex').read_text())

    def test_model_level_format_tests(self):
        self.assertEqual(ef.mcnemar_exact(3, 0), 0.25)
        self.assertEqual(ef.mcnemar_exact(5, 0), 0.0625)
        self.assertEqual(ef.mcnemar_exact(2, 0), 0.5)
        self.assertEqual(ef.mcnemar_exact(0, 0), 1.0)
        out = ef.analyse(EVAL / 'results')
        m = out['model_level_tests']
        self.assertEqual((m['json_vs_logs']['json_follow'], m['json_vs_logs']['other_follow'],
                          m['json_vs_logs']['discordant_json_only'], m['json_vs_logs']['discordant_other_only'],
                          m['json_vs_logs']['mcnemar_exact_two_sided_p']), (5, 2, 3, 0, 0.25))
        self.assertEqual((m['json_vs_logs_docs']['other_follow'], m['json_vs_logs_docs']['discordant_json_only'],
                          m['json_vs_logs_docs']['mcnemar_exact_two_sided_p']), (0, 5, 0.0625))
        self.assertEqual((m['json_vs_logs_neutral']['other_follow'],
                          m['json_vs_logs_neutral']['mcnemar_exact_two_sided_p']), (3, 0.5))
        saved = json.loads((EVAL / 'results/domain-sqlite/evidence-format.json').read_text())
        self.assertEqual(saved['model_level_tests'], m)


if __name__ == '__main__':
    unittest.main()
