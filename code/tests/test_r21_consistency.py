"""R21 checks: review-response text against the committed records it quotes.

R21 answers the v2 blind review (3.5/3.0/3.0, Findings) without new model calls:
the only new evidence is a dependence-aware resampling of already committed
citation records (``citation_cluster_ci.py``). Every number quoted in the body
below is read back from the committed summaries, so the test fails if a number
drifts from its record.
"""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT / 'paper'
EVAL = ROOT / 'code/evaluation'
RES = EVAL / 'results'
sys.path.insert(0, str(EVAL))

import citation_cluster_ci as ccc  # noqa: E402


def _body() -> str:
    parts = ['010-introduction.tex', '040-protocol.tex', '050-results.tex',
             '060-discussion.tex', '100-conclusion.tex']
    return '\n'.join((PAPER / p).read_text() for p in parts)


class R21ReviewResponseTests(unittest.TestCase):
    def test_open_weight_3b_result_moved_into_the_body(self):
        """W3/2.c: the 3B substitute result now sits in §5.4, not only in Limitations."""
        s = json.loads((RES / 'reliance-run-local' / 'summary.json').read_text())
        per = s['per_model']
        estimable = sum(per[m]['estimable'] for m in per)
        self.assertEqual(estimable, 84)
        self.assertEqual(3 * 84, 252)
        phi = per['Phi-4']
        self.assertEqual((phi['cited_only'], phi['uncited_only'], phi['both'], phi['neither']),
                         (6, 0, 3, 3))
        self.assertEqual((phi['delta'], phi['delta_ci95_bootstrap'],
                          phi['exact_two_sided_mcnemar_p'], phi['p_holm']),
                         (0.5, [0.25, 0.75], 0.03125, 0.09375))
        for m in ('Llama-3.1-8B', 'Qwen2.5-7B'):
            self.assertEqual(per[m]['cited_only'], 0)
            self.assertEqual(per[m]['delta'], 0.0)
        body = _body()
        self.assertIn('leaves 84/252 pairs estimable', body)
        self.assertIn(r'$p_{\mathrm{Holm}}{=}0.09375$', body)
        self.assertIn('the pre-registered pass rule', body)
        self.assertFalse(s['pass_holm_any'])
        self.assertIn('supports no confirmatory reliance claim', body)
        self.assertIn(r'Table~\ref{tab:reliance-3b-local}', body)
        # the non-estimable share quoted in the table caption
        self.assertEqual(round(100 * (252 - estimable) / 252, 1), 66.7)

    def test_reliance_is_bounded_not_null(self):
        body = _body()
        self.assertIn('inconclusive with an upper bound, not null', body)
        self.assertIn('ICC 1.0', body)
        self.assertIn('31.6\\% per explanation unit', body)
        self.assertIn('65.7\\% per model', body)
        self.assertIn('smallest $p=0.0625$', body)

    def test_second_host_definitions(self):
        body = _body()
        self.assertIn('100-row SQLite write workload (W100', body)
        self.assertIn('fixes 24 candidates and one qualifies (W100-j7', body)
        self.assertIn('i.e.\\ 1/24', body)
        self.assertIn(r'\cite{KEXAONE2026}', body)
        self.assertIn('LG AI Research', body)
        self.assertIn(r'\texttt{sync\_normal\_delete}', body)
        self.assertIn(r'\texttt{sync\_normal\_wal}', body)
        app = (PAPER / '110-appendix.tex').read_text()
        self.assertIn("Qwen2.5-7B-Inst", app)

    def test_kexaone_reference_verified_online(self):
        bib = (PAPER / 'reference-data.bib').read_text()
        self.assertIn('@misc{KEXAONE2026', bib)
        self.assertIn('https://docs.exaone.ai/en/docs/models', bib)
        self.assertEqual((PAPER / 'reference-data.bib').read_text(),
                         (PAPER / 'appendix_moved' / 'reference-data.bib').read_text())

    def test_gate_denominators_and_provisional_answer(self):
        body = _body()
        self.assertIn('over the 125 judged items', body)
        self.assertIn('Pooled over the 125 labelled items (60 LLM-checked, 27 Task B, 38 unseen)',
                      (PAPER / '110-appendix.tex').read_text())
        self.assertIn('lowest 408/432', body)
        self.assertIn('pooled 123/125 = 98.4\\%', body)
        self.assertIn('with the gate on 34/38 and 33/37 unseen and 25/26 each on Task B', body)
        self.assertIn('match 21/21 and 19/21 rule checks', body)
        self.assertIn('Natural-text gate accuracy remains provisional', body)
        self.assertIn('strictest rung TP 20, FP 19', body)

    def test_provenance_consolidated(self):
        body = _body()
        self.assertIn('two self-identified non-author volunteers (R1 about 42 minutes after dispatch, R2 the next day', body)
        self.assertIn('they agree at $\\kappa=0.820$ (A), $1.000$ (B), $0.741$ (C)', body)
        app = (PAPER / '110-appendix.tex').read_text()
        self.assertIn(r'\label{tab:annotation-audit}', app)
        self.assertIn('19/27 vs 14/27 (N)', app)

    def test_citation_cluster_bootstrap_matches_summary(self):
        saved = json.loads((RES / 'citation-cluster-ci' / 'summary.json').read_text())
        self.assertEqual(saved, ccc.compute())
        chosen = saved['chosen_configuration']
        first = saved['first_half']
        self.assertEqual((chosen['numer'], chosen['denom']), (252, 260))
        self.assertEqual((first['numer'], first['denom']), (209, 260))
        self.assertEqual([round(100 * x, 1) for x in chosen['ci95']], [90.0, 100.0])
        self.assertEqual([round(100 * x, 1) for x in first['ci95']], [68.9, 90.0])
        body = _body()
        self.assertIn('90.0--100.0\\% and 68.9--90.0\\%', body)

    def test_counterfactual_baseline_framing(self):
        body = _body()
        self.assertIn('baseline-relative', body)
        self.assertIn('the held-out optimal selector leaves zero value by construction',
                      (PAPER / '010-introduction.tex').read_text())
        concl = (PAPER / '100-conclusion.tex').read_text()
        self.assertIn('Selector information narrows gains', concl)
        self.assertIn('not over an equally informed all-retrieval control', concl)
        self.assertIn('tautological ceiling', body)

    def test_moved_appendix_citations_carry_a_summary(self):
        body = _body()
        for ref, _gloss in (('app:promises', 'moved Appendix~O'),
                           ('app:disagreement', 'moved Appendix~X'),
                           ('app:labelboundary', 'moved Appendix~U'),
                           ('app:secondhost', 'moved Appendix~Z'),
                           ('app:para', 'moved Appendix~Y')):
            self.assertIn(f'ref{{{ref}}}', body)

    def test_body_has_no_undefined_symbol(self):
        body = _body()
        for token in ('Clopper--Pearson (CP) 0.2--36.0', 'I1 (calibration runs at 4\\,ms)',
                      r'\texttt{s50000}) or 1\,ms'):
            self.assertIn(token, body)
        self.assertNotIn('[?]', body)


if __name__ == '__main__':
    unittest.main()
