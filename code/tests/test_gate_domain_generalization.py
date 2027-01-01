"""Checks for the cross-domain generalization probe of the deterministic gate.

The probe reads saved measured workloads (``results/gate-domain-generalization/evidence.json``)
and evaluates the frozen literal gate and structural layer on three non-kernel
rule domains.  Statements labels are constructed by the domain engine and by
the shared benchmark builder; no human label and no model call is involved.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EVAL = ROOT / 'code/evaluation'
RES = EVAL / 'results/gate-domain-generalization'
sys.path.insert(0, str(EVAL))

import gate_domain_generalization as gdg  # noqa: E402


class GateDomainGeneralizationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.evidence = json.loads((RES / 'evidence.json').read_text())
        cls.saved = json.loads((RES / 'summary.json').read_text())
        with tempfile.TemporaryDirectory() as d:
            cls.res = gdg.evaluate(RES / 'evidence.json', d)

    def test_reproducible_from_saved_evidence(self):
        self.assertEqual(self.res, self.saved)

    def test_frozen_modules_unchanged(self):
        f = self.res['frozen']
        self.assertTrue(f['unchanged'])
        self.assertEqual(f['verifier_gate_sha256'], gdg.FROZEN_VERIFIER_GATE_SHA256)
        self.assertEqual(f['verifier_gate_sha256_after'], gdg.FROZEN_VERIFIER_GATE_SHA256)

    def test_three_domains_and_counts(self):
        ev = self.evidence['domains']
        self.assertEqual(sorted(ev), ['firewall_policy', 'sla_threshold', 'sql_isolation'])
        self.assertEqual(self.res['overall']['all']['n'], 302)
        lat = self.res['overall']['latency_grammar']
        nat = self.res['overall']['domain_native']
        self.assertEqual((lat['positives'], lat['negatives']), (104, 106))
        self.assertEqual((nat['positives'], nat['negatives']), (46, 46))
        self.assertEqual(sum(d['excluded_degenerate']['n'] for d in self.res['domains'].values()), 4)
        self.assertTrue(self.res['labels_are_constructed'])

    def test_latency_grammar_transfers(self):
        lat = self.res['overall']['latency_grammar']
        self.assertEqual(lat['confusion'], {'tp': 92, 'fp': 4, 'fn': 12, 'tn': 102})
        self.assertEqual((lat['tpr'], lat['fpr'], lat['precision_ppv']), (0.8846, 0.0377, 0.9583))
        for name, expect in (('sql_isolation', (0.8824, 0.0286)),
                             ('firewall_policy', (0.8889, 0.0556)),
                             ('sla_threshold', (0.8824, 0.0286))):
            d = self.res['domains'][name]['latency_grammar']
            self.assertEqual((d['tpr'], d['fpr']), expect, name)
            # all misses are the paraphrase comparison family (4 per domain)
            pf = self.res['domains'][name]['per_family_latency']['comparison_paraphrase']
            self.assertEqual((pf['n'], pf['flagged_pos']), (4, 0), name)
        sl = self.res['overall']['structural_latency']
        self.assertEqual(sl['violation_recall'], 1.0)
        self.assertEqual(sl['valid_concordance'], 1.0)

    def test_domain_native_claims_are_outside_the_grammar(self):
        nat = self.res['overall']['domain_native']
        self.assertEqual(nat['confusion'], {'tp': 0, 'fp': 0, 'fn': 46, 'tn': 46})
        self.assertEqual(nat['silent_fn_rate'], 1.0)
        sn = self.res['overall']['structural_native']
        self.assertEqual(sn['verdicts'], {'violation': 0, 'valid': 0, 'abstain': 0, 'none': 92})
        self.assertEqual(sn['abstain_rate'], 0.0)

    def test_abstention_channels(self):
        for name in ('sql_isolation', 'firewall_policy', 'sla_threshold'):
            d = self.res['domains'][name]
            self.assertEqual(d['abstention']['incomplete_rationale'], {'n': 8, 'abstained': 8, 'rate': 1.0})
            cov = d['coverage_channel']
            self.assertEqual(cov['tpr'], 1.0)
            self.assertEqual(cov['positives_decided'] + cov['positives_non_estimable'], 16)
        cov = self.res['overall']['structural_native']['abstain_rate']
        self.assertEqual(cov, 0.0)

    def test_native_labels_follow_the_domain_engines(self):
        # concrete engine facts recorded in evidence.json must match the claims
        sql = self.evidence['domains']['sql_isolation']['rule_facts']
        self.assertTrue(sql['imm_wal']['second_writer_refused'])
        self.assertTrue(sql['def_wal']['first_writer_refused'])
        self.assertFalse(sql['def_wal']['both_committed'])
        fw = self.evidence['domains']['firewall_policy']['rule_facts']
        for cfg, f in fw.items():
            self.assertEqual(f['default_action'], 'deny', cfg)
        self.assertGreater(fw['fw_strict']['unreachable_rules'], 0)
        sla = self.evidence['domains']['sla_threshold']['rule_facts']
        self.assertGreater(sla['sla_t100_r1']['retries'], sla['sla_t100_r0']['retries'])
        # every native row's truth is the negation of its counter pair
        rows = self.res['domains']['sql_isolation']['statements']['native']
        by_fam = {}
        for r in rows:
            by_fam.setdefault(r['family'], []).append(r)
        for fam, rs in by_fam.items():
            self.assertEqual(sum(r['truth'] == 'violation' for r in rs), len(rs) // 2, fam)

    def test_paper_reports_the_probe_numbers(self):
        app = (ROOT / 'paper/110-appendix.tex').read_text()
        body = (ROOT / 'paper/050-results.tex').read_text()
        for t in ('TPR 88.5\\% (92/104', 'FPR 3.8\\% (4/106)', 'PPV 95.8\\%', '0/46 native violations',
                  '92/92 native statements', '24/24 cases', '8/48 one-sided positives',
                  '104/144 coverage cases', '302 statements remain'):
            self.assertIn(t, app)
        self.assertIn('on 40 official-documentation claims it flags 1/20 false and 1/20 true ($\\kappa=0$)', body)
        self.assertIn('As an abstention router it decides 2/40 and routes 38', body)


if __name__ == '__main__':
    unittest.main()
