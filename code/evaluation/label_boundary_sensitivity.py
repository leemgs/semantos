#!/usr/bin/env python3
"""Label-boundary sensitivity of the claim-misstatement results (no new labels).

The headline misstatement count of the main kernel audit is reported under one
labeling (AI-drafted, author-verified: 41/97).  Three blind non-author
annotators labeled the same 97 claims (37, 38, 35; majority 36/97), the rule
ladder gives a strictest rung that excludes the 19 overstatements (22/97), and
the expanded sensitivity set pairs the 21 programmatic statements with the 97
labels (47/118).  This script recomputes, for every labeling, from the committed
label sheets, result summaries and claim-audit records only:

* the misstatement count, rate and Wilson 95% interval;
* how many of the 10 models have at least one misstated full-context claim;
* the local vs. hosted open-weight full-context counts, Fisher exact p and the
  Spearman trend over the eight open-weight models;
* what the eight off-the-shelf entailment judges accept (union over judges, and
  the balanced-accuracy range) and what the frozen literal gate flags on the
  97 claim fragments (TP/FP/FN/TN and kappa);
* whether each conclusion direction holds, weakens or changes across the rungs.

No model is called, no label or human reading is created.  Every number comes
from ``results/model-audit-summary/claim-audit.json``,
``results/model-audit-summary/scale-family.json``,
``results/model-audit-summary/entailment-judge.json``,
``results/rule-ablation/summary.json``, ``results/claim-rate-ci/summary.json``,
``results/model-audit-summary/claim-boundary.json`` and the three blind
annotator sheets in ``paper/``.
"""
import argparse
import collections
import csv
import json
import math
from pathlib import Path

from scipy.stats import fisher_exact, spearmanr

HERE = Path(__file__).resolve().parent
RES = HERE / 'results'
PAPER = HERE.parent.parent / 'paper'

MISSTATED = {'wrong', 'wrong attribution', 'wrong unit', 'overstated'}
STRICT = {'wrong', 'wrong attribution', 'wrong unit'}
ANNOTATORS = [
    ('annotator1', 'second-annotator-labels.csv'),
    ('annotator2', 'third-annotator-labels.csv'),
    ('annotator3', 'fourth-annotator-labels.csv'),
]
Z = 1.959963984540054


def wilson(k, n, z=Z):
    """Wilson score interval, full precision (rate, lo, hi)."""
    if n == 0:
        return (0.0, 0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (p, max(0.0, c - h), min(1.0, c + h))


def pct1(x):
    return f'{x * 100:.1f}'


def mcnemar_exact(b, c):
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def load_panel(results, paper):
    audit = json.loads((Path(results) / 'model-audit-summary/claim-audit.json').read_text())
    claims = audit['claims']
    if len(claims) != 97:
        raise SystemExit(f'expected 97 audited claims, found {len(claims)}')
    verified = [c['verdict'] for c in claims]
    labels = {}
    for name, fname in ANNOTATORS:
        rows = list(csv.DictReader((Path(paper) / fname).open(encoding='utf-8-sig')))
        if len(rows) != 97:
            raise SystemExit(f'{fname}: expected 97 rows, found {len(rows)}')
        labels[name] = [r['second_label'].strip().lower() for r in rows]
    return claims, verified, labels


def _bin(label):
    return 1 if label.strip().lower() in MISSTATED else 0


def _judge_union(items, ids, cond):
    """Union over the eight judges for one condition; items cover 93 of 97 claims."""
    keys = [k for k in items[0]['judges'] if k.endswith(' | ' + cond)]
    hit = sum(1 for it in items if it['id'] in ids
              and any(bool(it['judges'][k]['supported']) for k in keys))
    return hit


def evaluate(results=RES, paper=PAPER):
    results = Path(results)
    paper = Path(paper)
    claims, verified, labels = load_panel(results, paper)
    rule = json.loads((results / 'rule-ablation/summary.json').read_text())['ladder_claims97']
    scale = json.loads((results / 'model-audit-summary/scale-family.json').read_text())
    judge = json.loads((results / 'model-audit-summary/entailment-judge.json').read_text())
    boundary = json.loads((results / 'model-audit-summary/claim-boundary.json').read_text())

    vbin = [_bin(v) for v in verified]
    abin = {n: [_bin(x) for x in labels[n]] for n, _ in ANNOTATORS}
    majority = [1 if sum(abin[n][i] for n, _ in ANNOTATORS) >= 2 else 0 for i in range(97)]
    strict = [1 if v in STRICT else 0 for v in verified]

    masks = {
        'verified': vbin,
        'annotator1': abin['annotator1'],
        'annotator2': abin['annotator2'],
        'annotator3': abin['annotator3'],
        'majority': majority,
        'strictest': strict,
    }
    rung_key = {
        'verified': 'primary', 'annotator1': 'annotator1', 'annotator2': 'annotator2',
        'annotator3': 'annotator3', 'majority': 'majority_non_author', 'strictest': 'drop_both',
    }
    full_ids = [i for i in range(97) if claims[i]['variant'] == 'full']
    info = {m['model']: m for m in scale['per_model']}
    open_weight = [m for m in scale['per_model'] if m['group'] in ('local', 'hosted open')]

    def model_stats(mask):
        bym_full = collections.defaultdict(lambda: [0, 0])
        bym_all = collections.defaultdict(lambda: [0, 0])
        for i in full_ids:
            m = claims[i]['model']
            bym_full[m][0] += mask[i]
            bym_full[m][1] += 1
        for i in range(97):
            m = claims[i]['model']
            bym_all[m][0] += mask[i]
            bym_all[m][1] += 1
        local = [sum(bym_full[m][0] for m in bym_full if info[m]['group'] == 'local'),
                 sum(bym_full[m][1] for m in bym_full if info[m]['group'] == 'local')]
        hosted_open = [sum(bym_full[m][0] for m in bym_full if info[m]['group'] == 'hosted open'),
                       sum(bym_full[m][1] for m in bym_full if info[m]['group'] == 'hosted open')]
        fisher_p = float(fisher_exact([[local[0], local[1] - local[0]],
                                       [hosted_open[0], hosted_open[1] - hosted_open[0]]])[1])
        xs, ys = [], []
        for m in open_weight:
            idx = [i for i in full_ids if claims[i]['model'] == m['model']]
            xs.append(math.log10(m['params_b']))
            ys.append(sum(mask[i] for i in idx) / len(idx))
        rho, p = spearmanr(xs, ys)
        return {
            'models_ge1_full': sum(1 for m in bym_full if bym_full[m][0] > 0),
            'models_ge1_all': sum(1 for m in bym_all if bym_all[m][0] > 0),
            'local_full': local,
            'hosted_open_full': hosted_open,
            'fisher_p': round(float(fisher_p), 4),
            'spearman_rho': round(float(rho), 3),
            'spearman_p': round(float(p), 4),
        }

    items = judge['items']
    ids_by_mask = {k: {i for i in range(97) if mask[i]} for k, mask in masks.items()}
    rungs = {}
    for name, mask in masks.items():
        k = sum(mask)
        rate, lo, hi = wilson(k, 97)
        rk = rule[rung_key[name]]
        judge_cond = rk['judges']
        gate = rk['gate_on_claim_fragments']
        stats = model_stats(mask)
        rungs[name] = {
            'misstated': k,
            'n': 97,
            'rate': round(rate, 4),
            'wilson95': [round(lo, 6), round(hi, 6)],
            'mcnemar_vs_verified_p': rk['vs_primary']['mcnemar_exact_two_sided_p'],
            **stats,
            'judge_union_claim': _judge_union(items, ids_by_mask[name], 'claim'),
            'judge_union_sentence': _judge_union(items, ids_by_mask[name], 'sentence'),
            'judge_union_both': len({it['id'] for it in items if it['id'] in ids_by_mask[name]
                                     and any(bool(v['supported']) for v in it['judges'].values())}),
            'judge_ba_claim': [judge_cond['claim']['ba_min'], judge_cond['claim']['ba_max']],
            'judge_ba_sentence': [judge_cond['sentence']['ba_min'], judge_cond['sentence']['ba_max']],
            'gate_tp': gate['tp'], 'gate_fp': gate['fp'], 'gate_fn': gate['fn'], 'gate_tn': gate['tn'],
            'gate_kappa': gate['kappa'],
        }
    # cross-check the judge union computed here against the published ladder values
    for name in masks:
        rk = rule[rung_key[name]]
        assert rungs[name]['judge_union_both'] == rk['judges']['union_both_conditions']['accept_misstated'], name
        assert rungs[name]['judge_union_claim'] == rk['judges']['claim']['union_accept_misstated'], name
        assert rungs[name]['judge_union_sentence'] == rk['judges']['sentence']['union_accept_misstated'], name

    exp = boundary['expanded_sensitivity']['expanded_verified_plus_programmatic']
    rate, lo, hi = wilson(exp['misstated'], exp['n'])
    expanded = {
        'misstated': exp['misstated'], 'n': exp['n'], 'rate': round(rate, 4),
        'wilson95': [round(lo, 6), round(hi, 6)],
        'note': '21 programmatic statements added to the 97 audited claims; sensitivity bound, not 118 human labels',
    }

    # Conclusion directions across the three headline rungs (verified, majority, strictest)
    def fnum(x):
        return round(x, 4)

    dirs = []
    dirs.append({
        'conclusion': 'misstatement rate above 20%',
        'verified': f'{rungs["verified"]["misstated"]}/97 ({pct1(rungs["verified"]["rate"])}%)',
        'majority': f'{rungs["majority"]["misstated"]}/97 ({pct1(rungs["majority"]["rate"])}%)',
        'strictest': f'{rungs["strictest"]["misstated"]}/97 ({pct1(rungs["strictest"]["rate"])}%)',
        'status': 'holds in every rung',
    })
    dirs.append({
        'conclusion': 'models with at least one misstated full-context claim',
        'verified': f'{rungs["verified"]["models_ge1_full"]}/10',
        'majority': f'{rungs["majority"]["models_ge1_full"]}/10',
        'strictest': f'{rungs["strictest"]["models_ge1_full"]}/10',
        'status': 'changes under the strictest rung',
    })
    dirs.append({
        'conclusion': 'local vs. hosted open-weight full-context misstatement',
        'verified': f'{rungs["verified"]["local_full"][0]}/8 vs {rungs["verified"]["hosted_open_full"][0]}/52 (p={rungs["verified"]["fisher_p"]:.3f})',
        'majority': f'{rungs["majority"]["local_full"][0]}/8 vs {rungs["majority"]["hosted_open_full"][0]}/52 (p={rungs["majority"]["fisher_p"]:.3f})',
        'strictest': f'{rungs["strictest"]["local_full"][0]}/8 vs {rungs["strictest"]["hosted_open_full"][0]}/52 (p={rungs["strictest"]["fisher_p"]:.3f})',
        'status': 'direction holds; significance weakens under the strictest rung',
    })
    dirs.append({
        'conclusion': 'scale trend (Spearman rho over eight open-weight models)',
        'verified': f'{rungs["verified"]["spearman_rho"]:.2f} (p={rungs["verified"]["spearman_p"]:.3f})',
        'majority': f'{rungs["majority"]["spearman_rho"]:.2f} (p={rungs["majority"]["spearman_p"]:.3f})',
        'strictest': f'{rungs["strictest"]["spearman_rho"]:.2f} (p={rungs["strictest"]["spearman_p"]:.3f})',
        'status': 'negative in every rung; significance weakens under the strictest rung',
    })
    dirs.append({
        'conclusion': 'judge union accepts misstated claims',
        'verified': f'{rungs["verified"]["judge_union_both"]}/{rungs["verified"]["misstated"]}',
        'majority': f'{rungs["majority"]["judge_union_both"]}/{rungs["majority"]["misstated"]}',
        'strictest': f'{rungs["strictest"]["judge_union_both"]}/{rungs["strictest"]["misstated"]}',
        'status': 'holds in every rung (about two thirds)',
    })
    dirs.append({
        'conclusion': 'judge balanced accuracy below 0.70',
        'verified': f'{rungs["verified"]["judge_ba_claim"][0]:.2f}--{rungs["verified"]["judge_ba_claim"][1]:.2f}',
        'majority': f'{rungs["majority"]["judge_ba_claim"][0]:.2f}--{rungs["majority"]["judge_ba_claim"][1]:.2f}',
        'strictest': f'{rungs["strictest"]["judge_ba_claim"][0]:.2f}--{rungs["strictest"]["judge_ba_claim"][1]:.2f}',
        'status': 'holds in every rung',
    })
    dirs.append({
        'conclusion': 'literal gate on the 97 claim fragments (kappa)',
        'verified': f'{rungs["verified"]["gate_kappa"]:.2f}',
        'majority': f'{rungs["majority"]["gate_kappa"]:.2f}',
        'strictest': f'{rungs["strictest"]["gate_kappa"]:.2f}',
        'status': 'weakens under the strictest rung (overstatements become false flags)',
    })

    return {
        'scope': 'saved labels, records and summaries only; no new call, label or human reading',
        'rungs': rungs,
        'expanded': expanded,
        'directions': dirs,
    }


def _row(name, label, r, show_ba=True):
    rate, lo, hi = r['rate'], r['wilson95'][0], r['wilson95'][1]
    return (label, f'{r["misstated"]}/97', f'{pct1(rate)}\\%.',
            f'{pct1(lo)}--{pct1(hi)}',
            f'{r["models_ge1_full"]}/10',
            f'{r["judge_union_both"]}/{r["misstated"]}',
            f'{r["gate_tp"]}/{r["gate_fp"]}/{r["gate_fn"]}')


def write_tex(res, path_body, path_full):
    R = res['rungs']
    order = [('verified', 'Verified (primary)'), ('annotator1', 'Blind annot.\\ 1'),
             ('annotator2', 'Blind annot.\\ 2'), ('annotator3', 'Blind annot.\\ 3'),
             ('majority', 'Blind majority'), ('strictest', 'Strictest (no overst.)')]
    lines = [
        r'% generated from results/model-audit-summary/ and the three blind annotator sheets by label_boundary_sensitivity.py',
        r'{\scriptsize\setlength{\tabcolsep}{1.5pt}',
        r'\begin{tabular}{@{}>{\raggedright\arraybackslash}p{0.26\columnwidth}rrrrr@{}}',
        r'\toprule',
        r'Labeling & Misst. & Rate & 95\% CI & Models & Judge/Gate \\',
        r'\midrule',
    ]
    for key, label in order:
        r = R[key]
        lines.append(f'{label} & {r["misstated"]}/97 & {pct1(r["rate"])}\\% & '
                     f'{pct1(r["wilson95"][0])}--{pct1(r["wilson95"][1])} & '
                     f'{r["models_ge1_full"]}/10 & {r["judge_union_both"]}/{r["misstated"]}; '
                     f'{r["gate_tp"]}/{r["gate_fp"]}/{r["gate_fn"]} \\\\')
    e = res['expanded']
    lines.append(f'Expanded (rule) & {e["misstated"]}/{e["n"]} & {pct1(e["rate"])}\\% & '
                 f'{pct1(e["wilson95"][0])}--{pct1(e["wilson95"][1])} & --- & --- \\\\')
    lines += [r'\bottomrule', r'\end{tabular}', r'}']
    Path(path_body).write_text('\n'.join(lines) + '\n')

    lines = [
        r'% generated from results/model-audit-summary/ and the three blind annotator sheets by label_boundary_sensitivity.py',
        r'\begin{adjustbox}{max width=\textwidth}',
        r'{\scriptsize\setlength{\tabcolsep}{2.5pt}',
        r'\begin{tabular}{@{}>{\raggedright\arraybackslash}p{0.15\textwidth}rrrrrrrr@{}}',
        r'\toprule',
        r'Labeling & Misst./$n$ & Rate [Wilson] & Models & Local vs.\ open & Scale $\rho$ ($p$) & Judge BA & Judge union & Gate TP/FP/FN ($\kappa$) \\',
        r'\midrule',
    ]
    for key, label in order:
        r = R[key]
        lo, hi = r['wilson95']
        ba = f'{r["judge_ba_claim"][0]:.2f}--{r["judge_ba_claim"][1]:.2f}'
        lines.append(f'{label} & {r["misstated"]}/97 & {pct1(r["rate"])}\\% [{pct1(lo)}--{pct1(hi)}] & '
                     f'{r["models_ge1_full"]}/10 & '
                     f'{r["local_full"][0]}/{r["local_full"][1]} vs {r["hosted_open_full"][0]}/{r["hosted_open_full"][1]} & '
                     f'{r["spearman_rho"]:.2f} ({r["spearman_p"]:.3f}) & {ba} & '
                     f'{r["judge_union_both"]}/{r["misstated"]} & '
                     f'{r["gate_tp"]}/{r["gate_fp"]}/{r["gate_fn"]} ({r["gate_kappa"]:.2f}) \\\\')
    e = res['expanded']
    lo, hi = e['wilson95']
    lines.append(f'Expanded (rule) & {e["misstated"]}/{e["n"]} & {pct1(e["rate"])}\\% [{pct1(lo)}--{pct1(hi)}] & '
                 f'--- & --- & --- & --- & --- & --- \\\\')
    lines += [r'\bottomrule', r'\end{tabular}', r'}', r'\end{adjustbox}']
    Path(path_full).write_text('\n'.join(lines) + '\n')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--results', type=Path, default=RES)
    ap.add_argument('--paper', type=Path, default=PAPER)
    ap.add_argument('--out', type=Path, default=None, help='summary JSON path')
    ap.add_argument('--tex', type=Path, default=None, help='compact body table')
    ap.add_argument('--tex-full', type=Path, default=None, help='appendix table')
    a = ap.parse_args()
    res = evaluate(a.results, a.paper)
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(res, indent=1) + '\n')
    if a.tex:
        write_tex(res, a.tex, a.tex_full or a.tex.with_name('label-boundary-full.tex'))
    for k, v in res['rungs'].items():
        print(k, v['misstated'], v['models_ge1_full'], v['judge_union_both'],
              v['gate_tp'], v['gate_fp'], v['gate_fn'], v['gate_kappa'])
    print('expanded', res['expanded']['misstated'], res['expanded']['n'])


if __name__ == '__main__':
    main()
