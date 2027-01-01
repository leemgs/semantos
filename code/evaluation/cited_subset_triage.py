#!/usr/bin/env python3
"""Cited-subset sufficiency as a triage screen for misstatement.

Extends cited_subset_misstatement.py: the deterministic cited-subset class
(cross = comparative claim whose cited set covers no compared configuration
set completely; 0/41 sufficient) is read as a screening test that flags a
claim for exact checking.  Reports sensitivity, specificity, predictive
values and likelihood ratios under every existing labeling, the verdict
decomposition by class, and model-cluster bootstrap intervals.  No new
label, call or observation is created; every count is recomputed from
committed files.

Inputs (committed only):
  * results/model-audit-summary/cited-subset-support.json
  * paper/{second,third,fourth}-annotator-labels.csv

    python3 cited_subset_triage.py
"""
import collections
import csv
import json
import math
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
MISSTATED = {'overstated', 'wrong', 'wrong unit', 'wrong attribution'}
STRICT = {'wrong', 'wrong unit', 'wrong attribution'}


def wilson(k, n):
    z = 1.959964
    ph = k / n
    den = 1 + z * z / n
    cen = (ph + z * z / (2 * n)) / den
    half = z * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / den
    return [round(cen - half, 4), round(cen + half, 4)]


def main():
    data = json.loads(
        (HERE / 'results' / 'model-audit-summary'
         / 'cited-subset-support.json').read_text())
    claims = data['claims']
    assert len(claims) == 77

    annotators = {}
    for name, prefix in (('blind1', 'second'), ('blind2', 'third'),
                         ('blind3', 'fourth')):
        rows = list(csv.DictReader(
            open(REPO / 'paper' / f'{prefix}-annotator-labels.csv')))
        col = [k for k in rows[0] if k.endswith('_label')][0]
        by_key = {}
        for r in rows:
            if r['variant'] != 'full':
                continue
            key = (r['model'], r['claim'])
            if key in by_key:
                assert by_key[key] == r[col], (name, key)
            by_key[key] = r[col]
        annotators[name] = by_key

    def is_misstated(claim, labeling):
        if labeling == 'verified':
            return claim['verdict'] in MISSTATED
        if labeling == 'strictest':
            return claim['verdict'] in STRICT
        if labeling == 'blind_majority':
            votes = sum(
                annotators[n][(claim['model'], claim['claim'])] in MISSTATED
                for n in annotators)
            return votes >= 2
        return annotators[labeling][(claim['model'], claim['claim'])] in MISSTATED

    def screen(subset, labeling):
        tp = sum(c['class'] == 'cross' and is_misstated(c, labeling)
                 for c in subset)
        fp = sum(c['class'] == 'cross' and not is_misstated(c, labeling)
                 for c in subset)
        fn = sum(c['class'] != 'cross' and is_misstated(c, labeling)
                 for c in subset)
        tn = sum(c['class'] != 'cross' and not is_misstated(c, labeling)
                 for c in subset)
        sens = tp / (tp + fn) if tp + fn else None
        spec = tn / (tn + fp) if tn + fp else None
        return {
            'tp': tp, 'fp': fp, 'fn': fn, 'tn': tn,
            'flagged': tp + fp, 'n': len(subset),
            'sensitivity': round(sens, 4),
            'sensitivity_wilson95': wilson(tp, tp + fn),
            'specificity': round(spec, 4),
            'specificity_wilson95': wilson(tn, tn + fp),
            'ppv': round(tp / (tp + fp), 4),
            'npv': round(tn / (tn + fn), 4),
            'lr_pos': round(sens / (1 - spec), 3) if spec < 1 else None,
            'lr_neg': round((1 - sens) / spec, 3) if spec > 0 else None,
        }

    labelings = ('verified', 'blind1', 'blind2', 'blind3',
                 'blind_majority', 'strictest')
    triage = {lab: screen(claims, lab) for lab in labelings}

    # Verdict decomposition by class (verified labels).
    decomp = {}
    for cls in ('cross', 'own', 'table'):
        sub = [c for c in claims if c['class'] == cls]
        decomp[cls] = dict(sorted(collections.Counter(
            c['verdict'] for c in sub).items()))
    overstated_by_class = dict(collections.Counter(
        c['class'] for c in claims if c['verdict'] == 'overstated'))

    # Model-cluster bootstrap for the verified screen.
    models = sorted({c['model'] for c in claims})
    by_model = {m: [c for c in claims if c['model'] == m] for m in models}
    rng = random.Random(20270101)
    boot = {'sensitivity': [], 'specificity': [], 'npv': []}
    for _ in range(20000):
        sample = []
        for _ in models:
            sample += by_model[rng.choice(models)]
        s = screen(sample, 'verified')
        for k in boot:
            boot[k].append(s[k])
    boot_ci = {}
    for k, vals in boot.items():
        vals.sort()
        boot_ci[k] = [round(vals[int(0.025 * len(vals))], 4),
                      round(vals[int(0.975 * len(vals))], 4)]

    summary = {
        'source': ('cited-subset-support.json classes/verdicts + '
                   'paper/{second,third,fourth}-annotator-labels.csv'),
        'screen': ('flag = cross-configuration claim (cited set never '
                   'covers every compared configuration, 0/41 sufficient); '
                   'pass = own-value or training-table claim'),
        'n_full_context_claims': len(claims),
        'triage_by_labeling': triage,
        'verified_model_cluster_bootstrap95': boot_ci,
        'verdict_decomposition_by_class': decomp,
        'overstated_by_class': overstated_by_class,
        'note': ('Screening association only: cross-configuration claims '
                 'are intrinsically harder and none has a sufficient cited '
                 'set, so the screen cannot separate unsupported-by-'
                 'citations from harder claim type, and it does not show '
                 'that citing rival runs would prevent misstatements. '
                 'Its use is triage: which claims need exact checking '
                 'first.'),
    }
    out = (HERE / 'results' / 'model-audit-summary'
           / 'cited-subset-triage.json')
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, indent=1, ensure_ascii=False) + '\n')
    print(json.dumps(summary, indent=1))
    print('wrote', out)


if __name__ == '__main__':
    main()
