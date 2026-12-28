"""Checks for the frozen non-author human-evaluation protocol (86 items).

Every row built in this file is a synthetic in-memory unit-test fixture only
(labeled ``UNIT-TEST-ONLY``): it is not data, not an annotation, and is never
written to disk or reported in the paper.  The frozen blind kit lives outside
the repository and its response columns are empty by design.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EVAL = ROOT / 'code/evaluation'
sys.path.insert(0, str(EVAL))

import human_eval_protocol as hep  # noqa: E402


def _blank_fixture(sheet):
    """Synthetic in-memory unit-test fixture of one blind sheet (only)."""
    spec = hep.SHEET_SPECS[sheet]
    rows = []
    for i in range(1, spec['n'] + 1):
        row = {c: '' for c in spec['columns']}
        row['item_id'] = spec['id_format'].format(i=i)
        for c in spec['columns']:
            if c in ('evidence_summary', 'explanation_text', 'statement_to_judge'):
                row[c] = f'UNIT-TEST-ONLY {c} {i}'
        rows.append(row)
    return rows


class HumanEvalProtocolTests(unittest.TestCase):
    def test_design_summary_matches_the_paper_numbers(self):
        s = hep.design_summary()
        self.assertEqual(s['sample_sizes'], [86, 38, 27, 21])
        self.assertEqual(s['wilson_half_width']['86'],
                         {'0.50': 0.103, '0.70': 0.095, '0.85': 0.075, '0.90': 0.064})
        self.assertEqual(s['wilson_half_width']['38'],
                         {'0.50': 0.152, '0.70': 0.14, '0.85': 0.113, '0.90': 0.098})
        self.assertEqual(s['wilson_half_width']['27'],
                         {'0.50': 0.176, '0.70': 0.164, '0.85': 0.133, '0.90': 0.117})
        self.assertEqual(s['wilson_half_width']['21'],
                         {'0.50': 0.197, '0.70': 0.183, '0.85': 0.15, '0.90': 0.133})
        self.assertEqual(s['kappa_ci95_half_width']['86'],
                         {'kappa_0.6': 0.169, 'kappa_0.7': 0.151, 'kappa_0.8': 0.127, 'kappa_0.9': 0.092})
        self.assertEqual(s['kappa_ci95_half_width']['38'],
                         {'kappa_0.6': 0.254, 'kappa_0.7': 0.227, 'kappa_0.8': 0.191, 'kappa_0.9': 0.139})
        self.assertEqual(s['kappa_ci95_half_width']['27'],
                         {'kappa_0.6': 0.302, 'kappa_0.7': 0.269, 'kappa_0.8': 0.226, 'kappa_0.9': 0.164})
        self.assertEqual(s['kappa_ci95_half_width']['21'],
                         {'kappa_0.6': 0.342, 'kappa_0.7': 0.305, 'kappa_0.8': 0.257, 'kappa_0.9': 0.186})
        mde = s['mcnemar_exact_mde']
        self.assertEqual(mde['86']['discordant_rate_0.2']['delta'], 0.69)
        self.assertEqual(mde['86']['discordant_rate_0.2']['implied_rate_difference'], 0.138)
        self.assertEqual(mde['86']['discordant_rate_0.3']['delta'], 0.57)
        self.assertEqual(mde['38']['discordant_rate_0.2']['delta'], None)
        self.assertEqual(mde['38']['discordant_rate_0.2']['max_power_at_delta_1'], 0.8)
        self.assertEqual(mde['38']['discordant_rate_0.3']['delta'], 0.83)
        self.assertEqual(mde['27']['discordant_rate_0.3']['delta'], 0.965)
        self.assertEqual(mde['27']['discordant_rate_0.2']['max_power_at_delta_1'], 0.461)
        self.assertEqual(mde['21']['discordant_rate_0.3']['delta'], None)
        self.assertEqual(mde['21']['discordant_rate_0.3']['max_power_at_delta_1'], 0.637)

    def test_wilson_and_kappa_helpers_are_consistent(self):
        lo, hi = hep.wilson_interval(43, 86)
        self.assertEqual(round(lo, 3), 0.397)
        self.assertEqual(round(hi, 3), 0.603)
        self.assertAlmostEqual((hi - lo) / 2, hep.wilson_half_width(86, 0.5), places=3)
        for k in (0.6, 0.7, 0.8, 0.9):
            for p in (0.5, 0.7):
                cells = hep.kappa_symmetric_cells(p, k)
                self.assertAlmostEqual(hep.kappa_from_cells(cells), k, places=12)
                eps = 1e-6
                for i in range(4):
                    up, dn = list(cells), list(cells)
                    up[i] += eps
                    dn[i] -= eps
                    fd = (hep.kappa_from_cells(tuple(up)) - hep.kappa_from_cells(tuple(dn))) / (2 * eps)
                    self.assertAlmostEqual(fd, hep.kappa_grad(cells)[i], places=5)

    def test_exact_mcnemar_threshold_and_power(self):
        self.assertEqual(hep._two_sided_exact_crit(5), -1)
        self.assertEqual(hep._two_sided_exact_crit(6), 0)
        self.assertGreaterEqual(hep.mcnemar_exact_power(86, 0.2, 0.69), 0.80)
        self.assertEqual(hep.mcnemar_min_detectable_delta(86, 0.2), 0.69)
        self.assertEqual(hep.mcnemar_min_detectable_delta(86, 0.3), 0.57)
        self.assertEqual(hep.mcnemar_min_detectable_delta(38, 0.2), None)
        self.assertEqual(hep.mcnemar_min_detectable_delta(27, 0.3), 0.965)

    def test_blind_template_validator_accepts_schema_and_rejects_leaks(self):
        for sheet in hep.SHEET_SPECS:
            rows = _blank_fixture(sheet)
            self.assertEqual(hep.validate_blind_template(sheet, rows), [])
            bad = [dict(r) for r in rows]
            bad[0]['gold_label'] = 'UNIT-TEST-ONLY'
            self.assertTrue(any('leaked columns' in e for e in hep.validate_blind_template(sheet, bad)))
            bad = [dict(r) for r in rows]
            spec = hep.SHEET_SPECS[sheet]
            bad[0][spec['label_columns'][0]] = 'Y'
            self.assertTrue(any('not empty' in e for e in hep.validate_blind_template(sheet, bad)))
            self.assertTrue(any('expected' in e for e in hep.validate_blind_template(sheet, rows[:2])))

    def test_return_sheet_validator_accepts_valid_and_flags_invalid_cells(self):
        a = _blank_fixture('A_unseen38')
        a[0]['has_factual_error'] = 'Y'
        a[0]['error_type'] = 'wrong_value'
        a[0]['notes'] = 'UNIT-TEST-ONLY note'
        a[1]['has_factual_error'] = 'Unclear'
        errors, summary = hep.validate_return_sheet('A_unseen38', a)
        self.assertEqual(errors, [])
        self.assertEqual(summary['filled']['has_factual_error'], 2)
        self.assertEqual(summary['blank']['has_factual_error'], 36)
        self.assertEqual(summary['notes_filled'], 1)
        bad = [dict(r) for r in a]
        bad[0]['has_factual_error'] = 'maybe'
        bad[0]['error_type'] = 'not_a_type'
        errors, _ = hep.validate_return_sheet('A_unseen38', bad)
        self.assertTrue(any('has_factual_error' in e for e in errors))
        self.assertTrue(any('error_type' in e for e in errors))

        b = _blank_fixture('B_taskB27')
        b[0]['contains_misstatement'] = 'Y'
        b[0]['misreports_training_table'] = 'N'
        errors, summary = hep.validate_return_sheet('B_taskB27', b)
        self.assertEqual(errors, [])
        self.assertEqual(summary['filled']['misreports_training_table'], 1)

        c = _blank_fixture('C_extra21')
        c[0]['verdict'] = 'overstated'
        errors, summary = hep.validate_return_sheet('C_extra21', c)
        self.assertEqual(errors, [])
        self.assertEqual(summary['filled']['verdict'], 1)
        bad = [dict(r) for r in c]
        bad[0]['verdict'] = 'unknown'
        errors, _ = hep.validate_return_sheet('C_extra21', bad)
        self.assertTrue(any('verdict' in e for e in errors))


if __name__ == '__main__':
    unittest.main()
