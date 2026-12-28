"""Checks for the deterministic claim-to-evidence verifier and repair gate (verifier_gate.py).

The gate is evaluated only on saved records and the released blind sheets; no model is
called.  Headline counts are recomputed from the checked-in results and the LaTeX table in
paper/verifier-gate.tex must equal the regenerated output.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT/'paper'
EVAL = ROOT/'code/evaluation'
sys.path.insert(0, str(EVAL))

import verifier_gate as vg  # noqa: E402

ALLOWED = ['s50000_aall', 's50000_aone', 's1000000_aall', 's1000000_aone']
RUNS = {
    's50000_aall': [126.36, 140.554, 94.81, 99.853, 93.049, 183.217, 109.519, 82.488, 87.387, 87.347],
    's50000_aone': [571.84, 272.927, 151.299, 254.509, 170.306, 430.654, 97.457, 89.789, 85.033, 150.643],
    's1000000_aall': [1023.152, 1000.735, 983.2, 1019.124, 1016.898, 960.925, 875.788, 974.613, 748.404, 927.701],
    's1000000_aone': [1036.014, 817.997, 1419.669, 985.673, 1010.901, 929.63, 965.994, 1027.923, 960.755, 985.365],
}


def kernel_evidence():
    ev = [{'id': 'training-table', 'kind': 'table',
           'values': {'s50000_aall': 132.9413, 's50000_aone': 277.4647,
                      's1000000_aall': 954.7558, 's1000000_aone': 1080.6555}},
          {'id': 'interaction', 'kind': 'graph', 'contrast_us': -18.62, 'edges': []}]
    for b in range(10):
        for c in ALLOWED:
            ev.append({'id': f'retrieval-3-{b}-{c}', 'kind': 'retrieval', 'config': c,
                       'period_ns': 3000000, 'p95_us': RUNS[c][b]})
    return ev


def sqlite_evidence():
    table = {'sync_normal_delete': 2404.271, 'sync_normal_wal': 99.496,
             'sync_off_delete': 154.458, 'sync_off_wal': 71.652}
    logs = {'sync_normal_delete': [1974.338, 1970.529, 1850.743, 1984.705, 1934.887, 1314.097, 1887.64, 2407.991, 2490.016, 1635.041],
            'sync_normal_wal': [48.361, 43.456, 43.88, 114.05, 54.163, 102.838, 43.716, 43.905, 81.203, 41.329],
            'sync_off_delete': [126.757, 169.124, 205.441, 125.534, 115.911, 110.46, 137.687, 141.83, 131.817, 130.565],
            'sync_off_wal': [53.592, 47.927, 64.783, 95.699, 61.892, 68.231, 46.04, 64.319, 95.479, 45.279]}
    ev = [{'id': 'training-table', 'kind': 'log',
           'text': 'Training summary over ten blocks per configuration, mean of the per-run P95 commit latency in microseconds: '
                   + '; '.join(f'{c} {v}' for c, v in table.items()) + '.'}]
    for b in range(10):
        for c in table:
            ev.append({'id': f'retrieval-{b}-{c}', 'kind': 'log',
                       'text': f'Benchmark log, retrieval block {b}: configuration {c} committed 200 write transactions of 10 rows; '
                               f'P95 commit latency {logs[c][b]} us.'})
    return ev


class GateRuleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kfacts = vg.Facts(kernel_evidence(), ALLOWED)
        cls.sfacts = vg.Facts(sqlite_evidence(), list(['sync_normal_delete', 'sync_normal_wal',
                                                       'sync_off_delete', 'sync_off_wal']))

    def test_facts_parse_both_evidence_formats(self):
        self.assertEqual(self.kfacts.n_blocks, 10)
        self.assertEqual(self.kfacts.block_wins['s50000_aall'], 8)
        self.assertEqual(self.kfacts.block_wins['s50000_aone'], 2)
        self.assertAlmostEqual(self.kfacts.mean['s50000_aall'], 110.458, places=3)
        self.assertEqual(self.sfacts.table['sync_off_wal'], 71.652)
        self.assertEqual(self.sfacts.block_wins['sync_normal_wal'], 8)
        self.assertEqual(self.sfacts.block_wins['sync_off_wal'], 2)
        self.assertEqual(self.sfacts.n_blocks, 10)

    def test_quantifier_overstatement_is_flagged_and_repaired(self):
        text = 'Individual retrieval runs consistently verify s50000_aall as having the lowest periodic wake-up latency.'
        flags = vg.run_checks(text, self.kfacts, [], 's50000_aall')
        self.assertIn('quantifier_overstatement', [f['rule'] for f in flags])
        rep = vg.repair_explanation(text, self.kfacts, flags, [], 's50000_aall')
        self.assertNotIn('consistently', rep.lower())
        self.assertEqual(vg.run_checks(rep, self.kfacts, [], 's50000_aall'), [])

    def test_frequency_threshold_check(self):
        text = 's50000_aall has latencies frequently dropping below 90 us in individual runs.'
        flags = vg.run_checks(text, self.kfacts, [], 's50000_aall')
        self.assertTrue(any(f['rule'] == 'quantifier_overstatement' and f.get('wins') == 3 for f in flags))
        rep = vg.repair_explanation(text, self.kfacts, flags, [], 's50000_aall')
        self.assertIn('3 of 10', rep)
        self.assertEqual(vg.run_checks(rep, self.kfacts, [], 's50000_aall'), [])

    def test_range_error_is_flagged_and_repaired(self):
        text = "'s50000_aall' has values ranging from 82.488 to 140.554 us."
        flags = vg.run_checks(text, self.kfacts, [], 's50000_aall')
        self.assertIn('range_error', [f['rule'] for f in flags])
        rep = vg.repair_explanation(text, self.kfacts, flags, [], 's50000_aall')
        self.assertIn('183.217', rep)
        self.assertEqual(vg.run_checks(rep, self.kfacts, [], 's50000_aall'), [])

    def test_wrong_unit_and_table_attribution(self):
        text = ("The training table shows that 's50000_aall' has a significantly lower average P95 latency "
                "(126.36 milliseconds) compared to other configurations.")
        flags = vg.run_checks(text, self.kfacts, [], 's50000_aall')
        rules = [f['rule'] for f in flags]
        self.assertIn('wrong_unit', rules)
        self.assertIn('significance_claim', rules)
        self.assertIn('table_attribution', rules)
        rep = vg.repair_explanation(text, self.kfacts, flags, [], 's50000_aall')
        rep = vg.repair_explanation(rep, self.kfacts, vg.run_checks(rep, self.kfacts, [], 's50000_aall'), [], 's50000_aall')
        self.assertIn('132.9413 us', rep)
        self.assertNotIn('significantly', rep)
        self.assertEqual(vg.run_checks(rep, self.kfacts, [], 's50000_aall'), [])

    def test_sqlite_superlative_error_and_doc_quote_exemption(self):
        text = ('The training summary shows sync_normal_wal has the lowest mean at 99.496 us, compared to '
                'sync_off_wal (71.652 us).')
        flags = vg.run_checks(text, self.sfacts, [], 'sync_normal_wal')
        self.assertIn('superlative_error', [f['rule'] for f in flags])
        # a phrase quoted from the supplied documentation is not a measured overstatement
        ev = sqlite_evidence() + [{'id': 'doc-wal', 'kind': 'doc',
                                   'text': 'There are advantages and disadvantages to using WAL instead of a rollback journal. '
                                           'Advantages include: WAL is significantly faster in most scenarios.'}]
        sf = vg.Facts(ev, list(['sync_normal_delete', 'sync_normal_wal', 'sync_off_delete', 'sync_off_wal']))
        quoted = ('According to the SQLite documentation, using the Write-Ahead Log (WAL) journaling mode '
                  'is significantly faster than the default rollback journal in most scenarios.')
        self.assertEqual(vg.run_checks(quoted, sf, [], 'sync_off_wal'), [])

    def test_one_sided_coverage_is_flagged_and_repaired(self):
        facts = self.kfacts
        ans = {'config': 's50000_aall',
               'cited_ids': ['training-table', 'retrieval-3-0-s50000_aall', 'retrieval-3-1-s50000_aall'],
               'explanation': 's50000_aall is the best choice.'}
        cov = vg.coverage_flag(ans, facts)
        self.assertIsNotNone(cov)
        self.assertTrue(cov['rivals'])
        rep, added = vg.repair_citations(ans, facts)
        self.assertEqual(len(added), 1)
        self.assertIsNone(vg.coverage_flag(rep, facts))
        self.assertEqual(rep['config'], ans['config'])

    def test_incomplete_explanation_is_abstained_not_flagged_as_claim(self):
        ans = {'config': 's50000_aall', 'cited_ids': [],
               'explanation': 'The retrieval values in blocks 0-4 are well below WN'}
        g = vg.gate_answer(ans, kernel_evidence(), ALLOWED)
        self.assertTrue(g['incomplete'])
        self.assertFalse(g['flags'])

    def test_superlative_scope_qualifiers_and_training_table(self):
        # qualified/local statistics are not global extremum claims
        for text in ('s50000_aone has the second-lowest mean P95 latency of 227.446 us.',
                     'The next lowest is s50000_aone at 227.446 us.',
                     's50000_aall has the lowest maximum P95 latency of 183.217 us.',
                     'In the training table, s50000_aall has the lowest latency at 132.9413 us.',
                     'The evidence says s50000_aall has a minimum of 82.488 us.'):
            flags = vg.run_checks(text, self.kfacts, [], 's50000_aall')
            self.assertNotIn('superlative_error', [f['rule'] for f in flags], text)
        # a false training-table superlative is still flagged
        flags = vg.run_checks('The training summary shows that s50000_aone has the lowest mean at 277.4647 us.',
                              self.kfacts, [], 's50000_aone')
        self.assertIn('superlative_error', [f['rule'] for f in flags])

    def test_table_attribution_does_not_cross_into_retrieval_clause(self):
        text = ('Across the measured data, s50000_aall averages 132.94 us in the training table '
                'and reaches down to 82.49 us in retrieval runs.')
        flags = vg.run_checks(text, self.kfacts, [], 's50000_aall')
        self.assertNotIn('table_attribution', [f['rule'] for f in flags])


class GateEvaluationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = vg.evaluate()

    def test_blind_sixty_items(self):
        b = self.res['blind']
        self.assertEqual((b['n'], b['human_positive']), (60, 30))
        g = b['gate']
        self.assertEqual((g['confusion']['tp'], g['confusion']['fp'], g['confusion']['fn'], g['confusion']['tn']),
                         (30, 3, 0, 27))
        self.assertEqual((g['agreement'], g['kappa']), (0.95, 0.9))
        # the three disagreements are the strict-quantifier cases; the gate passes 27 items with 0 human positives
        self.assertEqual((b['accepted']['n'], b['accepted']['human_positive']), (27, 0))
        self.assertEqual(b['accepted']['rate_wilson'][2], 0.1246)
        # the existing automatic proxy and the LLM judge, for comparison
        self.assertEqual((b['proxy']['confusion']['tp'], b['proxy']['confusion']['fn']), (14, 16))
        j = b['judges']['Gemini-3.1-Flash-Lite']
        self.assertEqual((j['confusion']['tp'], j['confusion']['fp'], j['confusion']['fn'], j['confusion']['tn']),
                         (29, 11, 1, 19))
        # transfer across the two evidence domains
        self.assertEqual(b['by_domain']['sqlite']['agreement'], 1.0)
        self.assertEqual((b['by_domain']['kernel']['confusion']['tp'], b['by_domain']['kernel']['confusion']['fp'],
                          b['by_domain']['kernel']['confusion']['fn']), (21, 3, 0))
        # every flagged blind explanation is repaired to pass the checks
        self.assertEqual(b['repair'], {'flagged': 33, 'clean_after_repair': 33})

    def test_full_context_verified_claims(self):
        f = self.res['full_context']
        self.assertEqual((f['n'], f['explanations_with_misstated_claim'], f['claims_full'], f['claims_misstated']),
                         (27, 25, 77, 32))
        self.assertEqual((f['gate']['confusion']['tp'], f['gate']['confusion']['fp'],
                          f['gate']['confusion']['fn'], f['gate']['confusion']['tn']), (25, 0, 0, 2))
        self.assertEqual(f['gate']['kappa'], 1.0)

    def test_all_330_items_and_repair(self):
        a = self.res['all330']
        self.assertEqual((a['total'], a['evaluated'], a['passed'], a['flagged']), (330, 330, 149, 181))
        self.assertEqual((a['clean_after_repair'], a['blocked_after_repair']), (179, 2))
        self.assertEqual(a['blocked_ids'], [{'id': 'e009', 'rules': ['unsupported_number']},
                                            {'id': 'e093', 'rules': ['unsupported_number']}])
        self.assertEqual(a['decision_unchanged'], 330)
        self.assertEqual((a['coverage_flagged_items'], a['coverage_repaired_items']), (245, 245))
        self.assertEqual(a['rules']['superlative_error'], 16)

    def test_main_fifty_answers(self):
        m = self.res['main50']
        self.assertEqual((m['answers'], m['one_sided'], m['citations_repaired'], m['coverage_clean_after']),
                         (50, 46, 46, 46))
        self.assertEqual((m['distinct_explanations'], m['distinct_flagged'], m['distinct_clean_after_repair']),
                         (27, 25, 25))
        self.assertEqual((m['decision_unchanged'], m['decision_unchanged_pct']), (50, 100.0))

    def test_paper_table_matches(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/'verifier-gate.tex'
            vg.write_tex(self.res, out)
            self.assertEqual(out.read_text(), (PAPER/'verifier-gate.tex').read_text())


if __name__ == '__main__':
    unittest.main()
