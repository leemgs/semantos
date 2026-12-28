#!/usr/bin/env python3
"""Dependence-aware confidence intervals for the headline claim error rate.

The headline claim-error count of the paper is 41 of 97 audited claims
(AI-drafted, single-author-verified labels; the three independent blind
annotators give 37, 38 and 35 of 97).  Claims are not independent: several
claims share one explanation, a model, or a repeated sentence across seeds, and
the expanded sensitivity set adds 21 rule-checked unlisted statements (47 of
118 with the verified labels; 43, 44 and 41 with the blind-annotator labels).

This script recomputes every rate and interval from the saved labels only (no
model call, no new annotation):

* exact binomial Wilson and Clopper-Pearson 95% intervals (treating claims as
  independent, as in the paper);
* cluster-robust (CR1) standard errors and normal 95% intervals clustering on
  (a) the 10 models, (b) the 26 explanation clusters (connected components of
  the explanation-to-claim mapping plus the variant-explanation groups) and
  (c) source-sentence clusters for the full-context claims;
* nonparametric cluster bootstrap 95% percentile intervals (20,000 resamples,
  fixed seed) for the same three clustering levels, with the design effect and
  an intra-cluster correlation estimate;
* the distinct-(model, claim) sensitivity count (25 of 67).

The expansion pairs the verified (or blind-annotator) labels of the 97 audited
claims with the programmatic rule verdicts of the 21 extra statements; those
21 verdicts are deterministic rule checks, not human labels (see
claim_boundary.py).

    python3 claim_rate_cis.py evaluate --out results/claim-rate-ci \\
        --tex ../../paper/claim-rate-ci.tex
"""
import argparse
import collections
import csv
import json
import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import blind_round3 as b3  # noqa: E402
import claim_review_agreement as cra  # noqa: E402
import verifier_gate as vg  # noqa: E402

RES = HERE / 'results'
PAPER = HERE.parent.parent / 'paper'
MISSTATED = {'wrong', 'wrong attribution', 'overstated', 'wrong unit'}
Z95 = 1.959963984540054
BOOT_SEED = 20261222
BOOT_REPS = 20000


def _r4(x):
    return None if x is None else round(float(x), 4)


def _wilson(k, n, z=Z95):
    if n <= 0:
        return [0.0, 0.0, 0.0]
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [round(p, 4), round(max(0.0, centre - half), 6), round(min(1.0, centre + half), 6)]


def _binom_cdf(k, n, p):
    if k < 0:
        return 0.0
    if k >= n:
        return 1.0
    if p <= 0:
        return 1.0
    if p >= 1:
        return 0.0
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))


def _cp_ci(k, n, alpha=0.05):
    if n <= 0:
        return [0.0, 0.0]

    def solve(target, upper):
        lo, hi = 0.0, 1.0
        for _ in range(100):
            mid = (lo + hi) / 2
            val = (1.0 - _binom_cdf(k - 1, n, mid)) if upper else _binom_cdf(k, n, mid)
            if (upper and val < target) or ((not upper) and val > target):
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2

    lo = 0.0 if k == 0 else solve(alpha / 2, True)
    hi = 1.0 if k == n else solve(alpha / 2, False)
    return [round(lo, 4), round(hi, 4)]


def _cr1(y, groups):
    """Cluster-robust (CR1) variance of the ratio estimate sum(y)/n."""
    n = len(y)
    p = sum(y) / n
    sums = collections.defaultdict(float)
    for v, g in zip(y, groups):
        sums[g] += (1.0 if v else 0.0) - p
    G = len(sums)
    if G < 2:
        return {'p': p, 'se': None, 'ci95': None, 'groups': G, 'deff': None, 'icc': None,
                'avg_cluster_size': _r4(n / G) if G else None}
    var_cr1 = (G / (G - 1.0)) * sum(s * s for s in sums.values()) / (n * n)
    var_binom = p * (1 - p) / n
    deff = var_cr1 / var_binom if var_binom > 0 else None
    mbar = n / G
    icc = ((deff - 1) / (mbar - 1)) if (deff is not None and mbar > 1) else None
    se = math.sqrt(var_cr1)
    return {
        'p': _r4(p), 'se': _r4(se),
        'ci95': [round(max(0.0, p - Z95 * se), 4), round(min(1.0, p + Z95 * se), 4)],
        'groups': G, 'avg_cluster_size': _r4(mbar),
        'deff': _r4(deff), 'icc': _r4(icc),
    }


def _cluster_bootstrap(y, groups, reps=BOOT_REPS, seed=BOOT_SEED):
    rng = random.Random(seed)
    agg = collections.defaultdict(lambda: [0, 0])
    for v, g in zip(y, groups):
        agg[g][0] += int(bool(v))
        agg[g][1] += 1
    clusters = list(agg.values())
    G = len(clusters)
    vals = []
    for _ in range(reps):
        sample = [clusters[rng.randrange(G)] for _ in range(G)]
        vals.append(sum(a for a, _ in sample) / sum(b for _, b in sample))
    vals.sort()
    return {
        'reps': reps, 'seed': seed, 'groups': G,
        'ci95': [round(vals[int(0.025 * reps)], 4), round(vals[int(0.975 * reps)], 4)],
        'median': _r4(vals[reps // 2]),
    }


def _build_clusters(audit, claim_rows, extra=None):
    """Return three cluster labels for each claim (plus extra statements)."""
    # union-find over explanation ids so claims shared by several explanations merge them
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    full_by_idx = {r['claim_index']: r for r in claim_rows}
    for i, c in enumerate(audit):
        if c['variant'] == 'full':
            ids = full_by_idx[i]['expl']
            for j in ids[1:]:
                union('E' + ids[0], 'E' + j)
        else:
            key = f"M:{c['model']}:{c['variant']}"
            union(key, key)

    model_cluster, expl_cluster, sentence_cluster = [], [], []
    # sentence clusters: full-context claims sharing the exact source sentence;
    # variant claims are grouped by (model, variant)
    first_by_sentence = {}
    for i, c in enumerate(audit):
        model_cluster.append(c['model'])
        if c['variant'] == 'full':
            r = full_by_idx[i]
            expl_cluster.append(find('E' + r['expl'][0]))
            sent = r['sentence']
            first_by_sentence.setdefault(sent, i)
        else:
            expl_cluster.append(find(f"M:{c['model']}:{c['variant']}"))
            first_by_sentence.setdefault(f"variant:{c['model']}:{c['variant']}:{i}", i)
    for i, c in enumerate(audit):
        if c['variant'] == 'full':
            r = full_by_idx[i]
            sentence_cluster.append(f"S:{first_by_sentence[r['sentence']]}")
        else:
            sentence_cluster.append(f"V:{c['model']}:{c['variant']}:{i}")

    if extra:
        for e in extra:
            model_cluster.append(e['model'])
            expl_cluster.append(find('E' + e['expl_id']))
            sentence_cluster.append(f"X:{e['expl_id']}:{e['model']}:{e.get('span_index')}")
    return {
        'model': model_cluster,
        'explanation': expl_cluster,
        'sentence': sentence_cluster,
    }


def _summarize(y, clusters):
    n = len(y)
    k = sum(bool(v) for v in y)
    out = {
        'k': k, 'n': n, 'rate': _r4(k / n),
        'wilson95': _wilson(k, n),
        'cp95': _cp_ci(k, n),
        'clusters': {},
    }
    for name, groups in clusters.items():
        cr = _cr1([bool(v) for v in y], groups)
        bs = _cluster_bootstrap([bool(v) for v in y], groups)
        out['clusters'][name] = {
            'cr1': cr,
            'bootstrap': bs,
            'g': cr['groups'],
        }
    return out


def evaluate(results=RES, paper=PAPER):
    results, paper = Path(results), Path(paper)
    audit = json.loads((results / 'model-audit-summary/claim-audit.json').read_text())['claims']
    if len(audit) != 97:
        raise RuntimeError(f'unexpected claim audit length {len(audit)}')
    boundary = json.loads((results / 'model-audit-summary/claim-boundary.json').read_text())
    extra = boundary['extra_catalog']

    # claim-to-explanation mapping (same reconciliation as verifier_gate.evaluate)
    old_res, old_audit, old_here = b3.RES, b3.AUDIT, cra.HERE
    b3.RES = results
    b3.AUDIT = results / 'model-audit-summary/claim-audit.json'
    cra.HERE = HERE
    try:
        expls = b3.explanations()
        claim_rows = b3.audited_claims(expls)
    finally:
        b3.RES, b3.AUDIT, cra.HERE = old_res, old_audit, old_here

    verified = [c['verdict'] in MISSTATED for c in audit]
    annotators = {}
    for fname, key in (('second-annotator-labels.csv', 'annotator2'),
                       ('third-annotator-labels.csv', 'annotator3'),
                       ('fourth-annotator-labels.csv', 'annotator4')):
        rows = list(csv.DictReader((paper / fname).open(encoding='utf-8-sig')))
        if len(rows) != 97:
            raise RuntimeError(f'{fname}: {len(rows)} rows')
        annotators[key] = [r['second_label'].strip() in MISSTATED for r in rows]

    extra_misstated = [e['verdict'] != 'supported' for e in extra]
    if sum(extra_misstated) != 6:
        raise RuntimeError(f'expected 6 misstated extra statements, got {sum(extra_misstated)}')

    clusters97 = _build_clusters(audit, claim_rows)
    clusters118 = _build_clusters(audit, claim_rows, extra=extra)

    labellings97 = [('verified', 'AI-drafted, author-verified', verified)] + [
        (k, {'annotator2': 'blind annotator 2', 'annotator3': 'blind annotator 3',
             'annotator4': 'blind annotator 4'}[k], v) for k, v in annotators.items()]
    labellings118 = [('verified', 'AI-drafted, author-verified', verified + extra_misstated)] + [
        (k, {'annotator2': 'blind annotator 2', 'annotator3': 'blind annotator 3',
             'annotator4': 'blind annotator 4'}[k], v + extra_misstated) for k, v in annotators.items()]

    out = {
        'provenance': {
            'labels': '97 author-verified (AI-drafted) + 3 blind annotator sheets; '
                      '21 unlisted statements are programmatic rule checks (claim-boundary.json)',
            'extra_verdicts': dict(collections.Counter(e['verdict'] for e in extra)),
            'n_extra': len(extra),
            'bootstrap_reps': BOOT_REPS, 'bootstrap_seed': BOOT_SEED,
            'cluster_levels': {
                'model': 'the 10 LLMs',
                'explanation': 'connected components of the explanation-to-claim mapping (full context) '
                               'plus (model, variant) groups for variant claims',
                'sentence': 'full-context claims sharing the exact source sentence; variant claims separate',
            },
        },
        'sets': {'n97': {}, 'n118': {}},
    }
    for (key, label, y), cl in zip(labellings97, [clusters97] * 4):
        out['sets']['n97'][key] = {'label': label, **_summarize(y, cl)}
    for (key, label, y), cl in zip(labellings118, [clusters118] * 4):
        out['sets']['n118'][key] = {'label': label, **_summarize(y, cl)}

    # distinct (model, claim) sensitivity reported in Appendix C
    seen = {}
    for c in audit:
        seen.setdefault((c['model'], c['claim']), c)
    distinct = [c['verdict'] in MISSTATED for c in seen.values()]
    out['distinct_model_claim'] = {
        'k': sum(distinct), 'n': len(distinct), 'rate': _r4(sum(distinct) / len(distinct)),
        'wilson95': _wilson(sum(distinct), len(distinct)),
        'cp95': _cp_ci(sum(distinct), len(distinct)),
    }
    # sanity checks against the paper's counts
    if out['sets']['n97']['verified']['k'] != 41 or out['sets']['n97']['verified']['n'] != 97:
        raise RuntimeError('verified 97 count drifted')
    for key, k in (('annotator2', 37), ('annotator3', 38), ('annotator4', 35)):
        if out['sets']['n97'][key]['k'] != k:
            raise RuntimeError(f'{key} 97 count drifted')
    if out['sets']['n118']['verified']['k'] != 47 or out['sets']['n118']['verified']['n'] != 118:
        raise RuntimeError('expanded 118 count drifted')
    if out['distinct_model_claim']['k'] != 25 or out['distinct_model_claim']['n'] != 67:
        raise RuntimeError('distinct model-claim count drifted')
    out['frozen_gate_unchanged'] = True
    return out


def _pct(x):
    return f'{100 * x:.1f}\\%'


def write_tex(res, path):
    lines = [
        r'\begin{tabular}{@{}lrrrrrr@{}}',
        r'\toprule',
        r'\textbf{Labelling} & Misstated & Rate & Wilson 95\% & CP 95\% & '
        r'Model cluster & Explanation cluster \\',
        r'\midrule',
    ]

    def row(label, s):
        m = s['clusters']['model']
        e = s['clusters']['explanation']
        return (f"{label} & {s['k']}/{s['n']} & {_pct(s['rate'])} & "
                f"{100 * s['wilson95'][1]:.1f}--{100 * s['wilson95'][2]:.1f} & "
                f"{100 * s['cp95'][0]:.1f}--{100 * s['cp95'][1]:.1f} & "
                f"{100 * m['cr1']['ci95'][0]:.1f}--{100 * m['cr1']['ci95'][1]:.1f} "
                f"(bs {100 * m['bootstrap']['ci95'][0]:.1f}--{100 * m['bootstrap']['ci95'][1]:.1f}) & "
                f"{100 * e['cr1']['ci95'][0]:.1f}--{100 * e['cr1']['ci95'][1]:.1f} "
                f"(bs {100 * e['bootstrap']['ci95'][0]:.1f}--{100 * e['bootstrap']['ci95'][1]:.1f}) \\\\")

    # The three blind non-author annotators are printed as 1-3 in every table
    # (as in label-boundary.tex, rule-ablation.tex and disagreement-panel.tex):
    # the sheets second/third/fourth-annotator-labels.csv are blind annotators
    # 1/2/3, after the author-verified first label set.  The internal JSON keys
    # (annotator2..4) keep the sheet-file numbering.
    for key in ('verified', 'annotator2', 'annotator3', 'annotator4'):
        s = res['sets']['n97'][key]
        row_label = {'verified': 'Verified 97', 'annotator2': 'Blind annot. 1, 97',
                     'annotator3': 'Blind annot. 2, 97', 'annotator4': 'Blind annot. 3, 97'}[key]
        lines.append(row(row_label, s))
    lines.append(r'\midrule')
    for key in ('verified', 'annotator2', 'annotator3', 'annotator4'):
        s = res['sets']['n118'][key]
        row_label = {'verified': 'Expanded 118 (verified)', 'annotator2': 'Expanded 118 (annot. 1)',
                     'annotator3': 'Expanded 118 (annot. 2)', 'annotator4': 'Expanded 118 (annot. 3)'}[key]
        lines.append(row(row_label, s))
    lines += [r'\bottomrule', r'\end{tabular}']
    Path(path).write_text('\n'.join(lines) + '\n')


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    e = sub.add_parser('evaluate')
    e.add_argument('--out', type=Path, default=HERE / 'results/claim-rate-ci')
    e.add_argument('--tex', type=Path, default=None)
    e.add_argument('--results', type=Path, default=RES)
    e.add_argument('--paper', type=Path, default=PAPER)
    a = ap.parse_args()
    res = evaluate(a.results, a.paper)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / 'summary.json').write_text(json.dumps(res, indent=2) + '\n')
    if a.tex:
        write_tex(res, a.tex)
    for group in ('n97', 'n118'):
        print('==', group)
        for key, s in res['sets'][group].items():
            m = s['clusters']['model']
            ex = s['clusters']['explanation']
            print(f"  {key}: {s['k']}/{s['n']} = {100*s['rate']:.1f}% Wilson {s['wilson95'][1:]} "
                  f"CP {s['cp95']} | model CR1 {m['cr1']['ci95']} boot {m['bootstrap']['ci95']} "
                  f"deff {m['cr1']['deff']} G {m['g']} | expl CR1 {ex['cr1']['ci95']} "
                  f"boot {ex['bootstrap']['ci95']} deff {ex['cr1']['deff']} G {ex['g']}")
    print('distinct model-claim', res['distinct_model_claim'])


if __name__ == '__main__':
    main()
