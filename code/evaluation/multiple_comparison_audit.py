#!/usr/bin/env python3
"""Multiplicity adjustment for the hypothesis tests quoted in the paper.

The paper quotes p values from several families of tests (citation binomials,
block sign tests, gate McNemar and permutation tests, reliance, the reader
evaluation, scale re-analyses and calibrations).  None of those p values was
adjusted for multiplicity.  This script collects every quoted hypothesis-test
p value from the committed result files only (no new model call, no new label,
no new observation), recomputes it from the stored counts where a count is
available, and reports Holm-Bonferroni (family-wise) and Benjamini-Hochberg
(FDR) adjusted p values for four grouping families and for the union:

* ``primary`` (m = 15): the tests of the paper's own primary analyses (both
  citation binomials, the two block sign tests, the four gate McNemar
  comparisons, the pooled reliance McNemar, the four reader sign tests and the
  two scale re-analyses);
* ``calibration`` (m = 4): the one-sided binomial calibration tests of
  Appendix A;
* ``gate_permutation`` (m = 4): the label-permutation tests of the gate on the
  blind 60 and Task B (p is the Monte-Carlo floor 1/(B+1) = 5e-5);
* ``reader_categories`` (m = 16): the 4 x 4 sign tests by repair category of
  Table 52;
* ``all_quoted`` (m = 39): the union of the four families.

For each family the script writes the raw p, the Holm-adjusted p and the
Benjamini-Hochberg q value.  A test is called significant when its adjusted
value is <= 0.05.  All tests are two-sided except the four calibration
binomials, which the paper quotes as one-sided tails.

    python3 multiple_comparison_audit.py evaluate --out results/multiple-comparison \\
        --tex-main ../../paper/multiple-comparison-main.tex \\
        --tex-all ../../paper/multiple-comparison-all.tex
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = HERE / 'results'
PAPER = HERE.parent.parent / 'paper'
ALPHA = 0.05
B_PERM = 20000


# --------------------------------------------------------------------------- #
# Exact tests (same definitions as promise_audit.py, claim_reliance_power.py
# and gate_stress_audit.py; duplicated here so the audit is self-contained).
# --------------------------------------------------------------------------- #
def binom_most_likely_two_sided(k: int, n: int, p0: float) -> float:
    """Two-sided exact binomial p: sum of outcomes no more likely than k."""
    probs = [math.comb(n, i) * p0 ** i * (1 - p0) ** (n - i) for i in range(n + 1)]
    obs = probs[k]
    return sum(p for p in probs if p <= obs * (1 + 1e-12))


def binom_tail_one_sided(k: int, n: int, p0: float) -> float:
    """One-sided upper-tail binomial p = P(X >= k)."""
    return sum(math.comb(n, i) * p0 ** i * (1 - p0) ** (n - i) for i in range(k, n + 1))


def sign_two_sided(k: int, n: int) -> float:
    """Two-sided exact sign test (binomial against 0.5)."""
    if n <= 0:
        return 1.0
    m = min(k, n - k)
    return min(1.0, 2.0 * sum(math.comb(n, i) for i in range(m + 1)) / 2 ** n)


def mcnemar_exact(b: int, c: int) -> float:
    """Exact two-sided McNemar p from the two discordant counts."""
    n = b + c
    if n == 0:
        return 1.0
    m = min(b, c)
    return min(1.0, 2.0 * sum(math.comb(n, i) for i in range(m + 1)) / 2 ** n)


# --------------------------------------------------------------------------- #
# Holm-Bonferroni and Benjamini-Hochberg adjusted p values.
# --------------------------------------------------------------------------- #
def holm_adjust(pvals: list[float]) -> list[float]:
    """Holm-Bonferroni step-down adjusted p values (same order as input)."""
    m = len(pvals)
    order = sorted(range(m), key=lambda i: pvals[i])
    adj = [0.0] * m
    running = 0.0
    for rank, i in enumerate(order):
        val = min(1.0, (m - rank) * pvals[i])
        running = max(running, val)
        adj[i] = running
    return adj


def bh_adjust(pvals: list[float]) -> list[float]:
    """Benjamini-Hochberg step-up q values (same order as input)."""
    m = len(pvals)
    order = sorted(range(m), key=lambda i: pvals[i])
    adj = [0.0] * m
    running = 1.0
    for rank in range(m - 1, -1, -1):
        i = order[rank]
        val = min(1.0, (m / (rank + 1)) * pvals[i])
        running = min(running, val)
        adj[i] = running
    return adj


# --------------------------------------------------------------------------- #
# Collecting the quoted tests from the committed results.
# --------------------------------------------------------------------------- #
def _load(path: Path):
    return json.loads(path.read_text())


def _add(tests, *, tid, family, block, label, short, p, source, detail):
    tests.append({'id': tid, 'primary': family, 'block': block, 'label': label,
                  'short': short, 'p': float(p), 'source': source, 'detail': detail})


def collect(res: Path = RES) -> tuple[list[dict], dict]:
    """Return the list of quoted tests and a small provenance dictionary."""
    tests: list[dict] = []
    inputs = []

    # 1. promises: two citation binomials and two block sign tests
    pa_path = res / 'model-audit-summary/promise-audit.json'
    pa = _load(pa_path)
    inputs.append('code/evaluation/results/model-audit-summary/promise-audit.json')
    b1 = pa['binomial']['one_sided_vs_quarter']
    b2 = pa['binomial']['first_half_vs_half']
    _add(tests, tid='citation_chosen_binomial', family=True, block='citations',
         label='Citation: chosen-configuration run, 252/260 vs. 25\\%',
         short='Citation: chosen run (252/260 vs.\\ 25\\%)',
         p=binom_most_likely_two_sided(b1['k'], b1['n'], b1['p0']),
         source='promise-audit.json binomial.one_sided_vs_quarter',
         detail={'k': b1['k'], 'n': b1['n'], 'p0': b1['p0'], 'reported_p': b1['p']})
    _add(tests, tid='citation_first_half_binomial', family=True, block='citations',
         label='Citation: first-half position, 209/260 vs. 50\\%',
         short='Citation: first half (209/260 vs.\\ 50\\%)',
         p=binom_most_likely_two_sided(b2['k'], b2['n'], b2['p0']),
         source='promise-audit.json binomial.first_half_vs_half',
         detail={'k': b2['k'], 'n': b2['n'], 'p0': b2['p0'], 'reported_p': b2['p']})
    for key, lab, short in (('5ms', 'Decision: block sign test, 5\\,ms (9/10)',
                             'Decision: block sign, 5\\,ms (9/10)'),
                            ('8ms', 'Decision: block sign test, 8\\,ms (8/10)',
                             'Decision: block sign, 8\\,ms (8/10)')):
        s = pa['block_sign_test'][key]
        _add(tests, tid=f'block_sign_{key}', family=True, block='decisions',
             label=lab, short=short, p=sign_two_sided(s['control_lower'], s['n']),
             source=f'promise-audit.json block_sign_test.{key}',
             detail={'k': s['control_lower'], 'n': s['n'], 'reported_p': s['p_two_sided']})

    # 2. gate McNemar and permutation tests (gate-stress summary)
    gs_path = res / 'gate-stress/summary.json'
    gs = _load(gs_path)
    inputs.append('code/evaluation/results/gate-stress/summary.json')
    st60 = gs['statistics']['blind60']
    stb = gs['statistics']['taskb27']
    for key, stats_ in (('blind60', st60), ('taskb27', stb)):
        m = stats_['mcnemar_vs_proxy']
        _add(tests, tid=f'gate_mcnemar_proxy_{key}', family=True, block='gate',
             label=('Gate vs.\\ automatic proxy, blind 60 (McNemar)' if key == 'blind60'
                    else 'Gate vs.\\ automatic proxy, Task B 27 (McNemar)'),
             short=('Gate vs.\\ proxy, blind 60 (McNemar)' if key == 'blind60'
                    else 'Gate vs.\\ proxy, Task B 27 (McNemar)'),
             p=mcnemar_exact(m['only_a_correct'], m['only_b_correct']),
             source=f'gate-stress/summary.json statistics.{key}.mcnemar_vs_proxy',
             detail={'only_gate_correct': m['only_a_correct'],
                     'only_proxy_correct': m['only_b_correct'],
                     'reported_p': m['exact_p']})
    jm = st60['mcnemar_vs_judge_gemini_3_1_flash_lite']
    _add(tests, tid='gate_mcnemar_judge_blind60', family=True, block='gate',
         label='Gate vs.\\ LLM judge, blind 60 (McNemar)',
         short='Gate vs.\\ LLM judge, blind 60 (McNemar)',
         p=mcnemar_exact(jm['only_a_correct'], jm['only_b_correct']),
         source='gate-stress/summary.json statistics.blind60.mcnemar_vs_judge_gemini_3_1_flash_lite',
         detail={'only_gate_correct': jm['only_a_correct'],
                 'only_proxy_correct': jm['only_b_correct'],
                 'reported_p': jm['exact_p']})
    # permutation tests (Monte-Carlo floor 1/(B+1); p reported as p < 1e-4)
    for key, stats_ in (('blind60', st60), ('taskb27', stb)):
        for metric in ('acc', 'kappa'):
            p_floor = stats_['permutation'][f'p_{metric}']
            _add(tests, tid=f'gate_permutation_{key}_{metric}', family=False,
                 block='gate_permutation',
                 label=f'Gate permutation, {key} ({metric})',
                 short=f'Gate permutation, {"blind 60" if key == "blind60" else "Task B 27"} ({metric})',
                 p=p_floor,  # one-sided Monte-Carlo floor 1/(B+1)
                 source=f'gate-stress/summary.json statistics.{key}.permutation.p_{metric}',
                 detail={'B': stats_['permutation']['B'], 'p_floor': p_floor,
                         'note': 'one-sided label-permutation Monte-Carlo floor 1/(B+1); '
                                 'the paper quotes p < 1e-4'})
    # unseen 38 gate-vs-proxy McNemar (blind-extension summary)
    be_path = res / 'blind-extension/summary.json'
    be = _load(be_path)
    inputs.append('code/evaluation/results/blind-extension/summary.json')
    un = be['unseen']['mcnemar_vs_proxy']
    _add(tests, tid='gate_mcnemar_proxy_unseen38', family=True, block='gate',
         label='Gate vs.\\ automatic proxy, unseen 38 (McNemar)',
         short='Gate vs.\\ proxy, unseen 38 (McNemar)',
         p=mcnemar_exact(un['only_gate_correct'], un['only_proxy_correct']),
         source='blind-extension/summary.json unseen.mcnemar_vs_proxy',
         detail={'only_gate_correct': un['only_gate_correct'],
                 'only_proxy_correct': un['only_proxy_correct'],
                 'reported_p': un['exact_p']})

    # 3. reliance pooled McNemar
    rp_path = res / 'reliance-power/summary.json'
    rp = _load(rp_path)
    inputs.append('code/evaluation/results/reliance-power/summary.json')
    rpo = rp['observed_estimable_summary']
    _add(tests, tid='reliance_pooled_mcnemar', family=True, block='reliance',
         label='Reliance: pooled estimable seeds (McNemar)',
         short='Reliance: pooled estimable seeds (McNemar)',
         p=mcnemar_exact(rpo['cited_only'], rpo['uncited_only']),
         source='reliance-power/summary.json observed_estimable_summary',
         detail={'cited_only': rpo['cited_only'], 'uncited_only': rpo['uncited_only'],
                 'n': rpo['n'], 'reported_p': rpo['exact_two_sided_mcnemar_p']})

    # 4. reader evaluation: overall (main text) and by category (appendix)
    rd = be['reader_eval']
    overall = rd['overall']
    for key, lab, short in (
            ('more_faithful', 'Reader: faithful (sign test, 28 pairs)', 'Reader: faithful (28 pairs)'),
            ('more_readable', 'Reader: readable (sign test, 28 pairs)', 'Reader: readable (28 pairs)'),
            ('better_for_decision', 'Reader: decision usefulness (sign test)',
             'Reader: decision (28 pairs)'),
            ('any_awkward_or_false_claim', 'Reader: awkward or false claim (sign test)',
             'Reader: awkward/false claim')):
        o = overall[key]
        n = o['repaired'] + o['original']
        _add(tests, tid=f'reader_overall_{key}', family=True, block='reader',
             label=lab, short=short, p=sign_two_sided(o['repaired'], n),
             source=f'blind-extension/summary.json reader_eval.overall.{key}',
             detail={'repaired': o['repaired'], 'original': o['original'],
                     'reported_p': o['sign_p']})
    cat_short = {'natural_clean_repair': 'clean natural repair',
                 'natural_awkward_repair': 'natural awkward repair',
                 'natural_overcorrection': 'natural over-correction',
                 'benchmark_overcorrection': 'benchmark over-correction'}
    dim_short = {'more_faithful': 'faithful', 'more_readable': 'readable',
                 'better_for_decision': 'decision',
                 'any_awkward_or_false_claim': 'awkward/false claim'}
    for cat, dims in rd['by_category'].items():
        for key, o in dims.items():
            if not isinstance(o, dict) or 'sign_p' not in o:
                continue
            n = o['repaired'] + o['original']
            _add(tests, tid=f'reader_{cat}_{key}', family=False, block='reader_categories',
                 label=f'Reader by category, {cat.replace("_", " ")}: {key.replace("_", " ")}',
                 short=f'{cat_short.get(cat, cat)}: {dim_short.get(key, key)}',
                 p=sign_two_sided(o['repaired'], n),
                 source=f'blind-extension/summary.json reader_eval.by_category.{cat}.{key}',
                 detail={'repaired': o['repaired'], 'original': o['original'],
                         'reported_p': o['sign_p']})

    # 5. scale re-analyses (recomputed from the per-model table with scipy)
    sf_path = res / 'model-audit-summary/scale-family.json'
    sf = _load(sf_path)
    inputs.append('code/evaluation/results/model-audit-summary/scale-family.json')
    try:
        from scipy import stats as _scipy_stats
    except Exception:  # pragma: no cover - scipy is in requirements
        _scipy_stats = None
    rows = [r for r in sf['per_model'] if r['group'] in ('local', 'hosted open')]
    if _scipy_stats is not None:
        rho, p_rho = _scipy_stats.spearmanr([math.log(r['params_b']) for r in rows],
                                            [r['misstated'] / r['claims'] for r in rows])
        loc, hos = sf['groups']['local'], sf['groups']['hosted open']
        _or, p_fisher = _scipy_stats.fisher_exact(
            [[loc['misstated'], loc['claims'] - loc['misstated']],
             [hos['misstated'], hos['claims'] - hos['misstated']]])
        p_spearman, p_fisher = float(p_rho), float(p_fisher)
    else:
        p_spearman = float(sf['spearman_logparams_vs_misstated_share']['p'])
        p_fisher = float(sf['fisher_local_vs_hosted_open']['p'])
        rho = sf['spearman_logparams_vs_misstated_share']['rho']
    _add(tests, tid='scale_spearman', family=True, block='scale',
         label='Scale: Spearman $\\rho$ of log parameters vs.\\ misstated share (8 open-weight models)',
         short='Scale: Spearman $\\rho$ (8 open-weight models)',
         p=p_spearman, source='scale-family.json spearman_logparams_vs_misstated_share (recomputed)',
         detail={'rho': round(float(rho), 3), 'models': len(rows),
                 'reported_p': sf['spearman_logparams_vs_misstated_share']['p'],
                 'preregistered': False})
    _add(tests, tid='scale_fisher', family=True, block='scale',
         label='Scale: Fisher exact, local vs.\\ hosted open-weight claims (7/8 vs.\\ 21/52)',
         short='Scale: Fisher exact (local vs.\\ hosted open)',
         p=p_fisher, source='scale-family.json fisher_local_vs_hosted_open (recomputed)',
         detail={'odds_ratio': round(float(sf['fisher_local_vs_hosted_open']['odds_ratio']), 3),
                 'reported_p': sf['fisher_local_vs_hosted_open']['p'],
                 'preregistered': False})

    # 6. calibration one-sided binomials (Appendix A; controlled analysis.json)
    ca_path = res / 'controlled-2026-09-26/analysis.json'
    ca = _load(ca_path)
    inputs.append('code/evaluation/results/controlled-2026-09-26/analysis.json')
    authored = [r for r in ca['safety_replay'] if r['alpha'] == 0.05]
    kk = {r['period_ms']: (r['counts']['fn'], r['counts']['tp'] + r['counts']['fn'])
          for r in authored}
    for period in (5, 8):
        k, n = kk[period]
        for p0 in (0.05, 0.10):
            _add(tests, tid=f'calibration_{period}ms_p{int(p0*100)}', family=False,
                 block='calibration',
                 label=f'Calibration: unsafe acceptance {k}/{n} vs.\\ {int(p0*100)}\\% ({period}\\,ms)',
                 short=f'Calibration {period}\\,ms: {k}/{n} vs.\\ {int(p0*100)}\\% (one-sided)',
                 p=binom_tail_one_sided(k, n, p0),
                 source='controlled-2026-09-26/analysis.json safety_replay (alpha=0.05)',
                 detail={'k': k, 'n': n, 'p0': p0, 'one_sided': True})

    prov = {
        'script': 'code/evaluation/multiple_comparison_audit.py',
        'note': 'Recomputes Holm-Bonferroni and Benjamini-Hochberg (FDR) adjusted p values '
                'for every hypothesis test whose p value the paper quotes, from the committed '
                'result files only; no new model call, no new label, no new observation.',
        'alpha': ALPHA,
        'all_tests_two_sided_except_calibration': True,
        'permutation_note': 'Four gate permutation p values are one-sided Monte-Carlo floors '
                            '1/(B+1) with B=20,000 (=5e-5); the paper quotes them as p<1e-4.',
        'inputs': inputs,
    }
    return tests, prov


def evaluate(res: Path = RES) -> dict:
    tests, prov = collect(res)
    families: dict[str, list[int]] = {'primary': [], 'calibration': [], 'gate_permutation': [],
                                      'reader_categories': [], 'all_quoted': []}
    for i, t in enumerate(tests):
        if t['primary']:
            families['primary'].append(i)
        if t['block'] in ('calibration', 'gate_permutation', 'reader_categories'):
            families[t['block']].append(i)
        families['all_quoted'].append(i)
    out_fams = {}
    for name, idx in families.items():
        ps = [tests[i]['p'] for i in idx]
        holm = holm_adjust(ps)
        bh = bh_adjust(ps)
        rows = []
        for j, i in enumerate(idx):
            t = tests[i]
            rows.append({
                'id': t['id'], 'short': t['short'], 'block': t['block'],
                'p': t['p'], 'holm': holm[j], 'bh': bh[j],
                'significant_holm': holm[j] <= ALPHA,
                'significant_bh': bh[j] <= ALPHA,
            })
        out_fams[name] = {
            'm': len(idx),
            'holm_rejected': sorted(r['id'] for r in rows if r['significant_holm']),
            'bh_rejected': sorted(r['id'] for r in rows if r['significant_bh']),
            'rows': sorted(rows, key=lambda r: (r['p'], r['id'])),
        }
    return {'provenance': prov, 'tests': tests, 'families': out_fams}


# --------------------------------------------------------------------------- #
# LaTeX tables
# --------------------------------------------------------------------------- #
def _fmt_p(p: float) -> str:
    """Compact p value for a LaTeX table."""
    if p >= 0.001:
        return f'{p:.3f}'
    if p >= 1e-4:
        return f'{p:.5f}'.rstrip('0').rstrip('.')
    exp = math.floor(math.log10(p))
    mant = p / 10 ** exp
    if mant >= 9.95:
        mant /= 10
        exp += 1
    return f'${mant:.1f}\\times10^{{{exp}}}$'


def _main_table(res: dict) -> str:
    fam = res['families']['primary']
    lines = [r'\begin{tabular}{@{}lrrr@{}}', r'\toprule',
             r'\textbf{Primary test ($m=15$)} & $p$ & Holm & BH (FDR) \\', r'\midrule']
    for row in fam['rows']:
        lines.append(f"{row['short']} & {_fmt_p(row['p'])} & {_fmt_p(row['holm'])} & "
                     f"{_fmt_p(row['bh'])} \\\\")
    lines += [r'\bottomrule', r'\end{tabular}']
    return '\n'.join(lines) + '\n'


def _all_table(res: dict) -> str:
    fam = res['families']['all_quoted']
    block_title = {'citations': 'Citations', 'decisions': 'Decision sign tests',
                   'gate': 'Gate (McNemar)', 'gate_permutation': 'Gate (permutation)',
                   'reliance': 'Reliance', 'reader': 'Reader evaluation (overall)',
                   'reader_categories': 'Reader evaluation (by category)',
                   'scale': 'Scale re-analyses', 'calibration': 'Calibration (one-sided)'}
    blocks = list(block_title)
    lines = [r'\begin{tabular}{@{}lrrr@{}}', r'\toprule',
             r'\textbf{Quoted test (all 39)} & $p$ & Holm & BH (FDR) \\', r'\midrule']
    for bi, block in enumerate(blocks):
        rows = sorted([r for r in fam['rows'] if r['block'] == block], key=lambda r: (r['p'], r['short']))
        if not rows:
            continue
        if bi:
            lines.append(r'\midrule')
        lines.append(f"\\multicolumn{{4}}{{@{{}}l}}{{\\textit{{{block_title[block]}}}}} \\\\")
        for row in rows:
            lines.append(f"{row['short']} & {_fmt_p(row['p'])} & {_fmt_p(row['holm'])} & "
                         f"{_fmt_p(row['bh'])} \\\\")
    lines += [r'\bottomrule', r'\end{tabular}']
    return '\n'.join(lines) + '\n'


def write_tex(res: dict, path_main: Path | None, path_all: Path | None) -> None:
    if path_main:
        Path(path_main).write_text(_main_table(res))
    if path_all:
        Path(path_all).write_text(_all_table(res))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest='cmd', required=True)
    e = sub.add_parser('evaluate', help='recompute the adjustments from saved results')
    e.add_argument('--results', type=Path, default=RES)
    e.add_argument('--out', type=Path, default=HERE / 'results/multiple-comparison')
    e.add_argument('--tex-main', type=Path, default=None)
    e.add_argument('--tex-all', type=Path, default=None)
    a = ap.parse_args()
    res = evaluate(a.results)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / 'summary.json').write_text(json.dumps(res, indent=2) + '\n')
    write_tex(res, a.tex_main, a.tex_all)
    for name, fam in res['families'].items():
        print(f"{name}: m={fam['m']}  Holm rejected {len(fam['holm_rejected'])}  "
              f"BH rejected {len(fam['bh_rejected'])}")
        for row in fam['rows']:
            print(f"  {row['id']:36s} p={row['p']:.4g}  Holm={row['holm']:.4g}  "
                  f"BH={row['bh']:.4g}  {'*' if row['significant_bh'] else ''}")


if __name__ == '__main__':
    main()
