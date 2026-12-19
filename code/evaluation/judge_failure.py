#!/usr/bin/env python3
"""Why LLM judges fail to audit explanations: same four judges, two tasks.

Reads the saved multi-LLM cross-check (results/model-crosscheck/summary.json
and records.jsonl) and compares the two uses of the same judges:

* on the 97 audited claims (the label hidden), each judge is asked to verify
  one given claim against the evidence;
* on the distinct explanations behind the 358 proxy-scored answers, each judge
  is asked, open-endedly, whether the explanation contains any false or
  overstated statement about the evidence.

The script recomputes pairwise Cohen's kappa among the judges for both tasks,
the flag-propensity ordering of the four judges on their 79 common items, and
whether an item follows a single severity threshold. No API call is made and
nothing outside the paths given on the command line is written.

    python3 judge_failure.py
    python3 judge_failure.py --out summary.json --tex ../paper/judge-failure.tex
"""
import argparse
import itertools
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from claim_review_agreement import cohen_kappa  # noqa: E402

SHORT = {'Gemini-3.5-Flash-Lite': 'G-3.5', 'Gemini-3.1-Flash-Lite': 'G-3.1',
         'Nemotron-3.5-Lightning': 'N-Light', 'Nemotron-3-Nano-30B-A3B': 'N-Nano'}


def latest_valid(path):
    """Latest valid answer per (judge, part, item_id); retries overwrite."""
    out = {}
    for line in Path(path).read_text().splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        if r.get('status') == 'valid' and r.get('answer') is not None:
            out[(r['judge'], r['part'], r['item_id'])] = r['answer']
    return out


def explained_items(latest, judge, part='explanations'):
    return {i for (j, p, i) in latest if j == judge and p == part}


def pairwise_explanations(latest, judges):
    pairs = {}
    for a, b in itertools.combinations(judges, 2):
        common = sorted(explained_items(latest, a) & explained_items(latest, b))
        x = [bool(latest[(a, 'explanations', i)]['contains_misstatement']) for i in common]
        y = [bool(latest[(b, 'explanations', i)]['contains_misstatement']) for i in common]
        po, k = cohen_kappa(x, y)
        pairs[f'{a}|{b}'] = {'n': len(common), 'agreement': round(po, 3), 'kappa': round(k, 3),
                             'flagged_a': sum(x), 'flagged_b': sum(y)}
    return pairs


def analyse(crosscheck):
    crosscheck = Path(crosscheck)
    summary = json.loads((crosscheck/'summary.json').read_text())
    latest = latest_valid(crosscheck/'records.jsonl')
    judges = list(summary['judges'])

    # pairwise inter-judge agreement on the 97 claims (already scored in summary)
    claim_pairs = summary['claims']['pairwise']

    # pairwise inter-judge agreement on the explanations they both scored
    expl_pairs = pairwise_explanations(latest, judges)

    # the 79 items all four judges scored: flag propensity and threshold ordering
    common = sorted(set.intersection(*(explained_items(latest, j) for j in judges)))
    flags = {j: {i: bool(latest[(j, 'explanations', i)]['contains_misstatement']) for i in common}
             for j in judges}
    counts = {j: sum(flags[j].values()) for j in judges}
    severity = sorted(judges, key=lambda j: (counts[j], judges.index(j)))
    patterns = Counter(tuple(flags[j][i] for j in severity) for i in common)
    threshold_consistent = 0
    for i in common:
        seen_true, ok = False, True
        for j in severity:
            if flags[j][i]:
                seen_true = True
            elif seen_true:
                ok = False
        threshold_consistent += ok
    union_flagged = sum(any(flags[j][i] for j in judges) for i in common)
    unanimous = sum(all(flags[j][i] for j in judges) for i in common)
    majority = sum(sum(flags[j][i] for j in judges) * 2 > len(judges) for i in common)

    # the automatic proxies on the same 79 items: take the per-judge counts of a
    # judge whose valid set is exactly the common set (both_flagged + proxy_only)
    proxy_counts = None
    for j in judges:
        if explained_items(latest, j) == set(common):
            pj = summary['explanations']['per_judge'][j]
            proxy_counts = {'flagged': pj['both_flagged'] + pj['proxy_only'],
                            'both_flagged': pj['both_flagged'], 'proxy_only': pj['proxy_only']}
            break
    if proxy_counts is None:
        raise SystemExit('no judge covers exactly the common item set')

    per_judge = {}
    for j in judges:
        c = summary['claims']['per_judge'][j]
        e = summary['explanations']['per_judge'][j]
        per_judge[j] = {
            'claims_valid': c['valid'], 'claims_agreement_bin': c['agreement_bin'],
            'claims_kappa_bin': c['kappa_bin'], 'claims_kappa_7': c['kappa_7'],
            'expl_valid': e['valid'], 'expl_flagged': e['flagged_items'],
            'expl_flagged_pct': e['flagged_pct'], 'expl_kappa_with_proxy': e['kappa_with_proxy'],
            'expl_agreement_with_proxy': e['agreement_with_proxy'],
            'expl_both_flagged': e['both_flagged'], 'expl_judge_only': e['judge_only'],
            'expl_proxy_only': e['proxy_only']}

    claim_kappas = [v['kappa'] for v in claim_pairs.values()]
    expl_kappas = [v['kappa'] for v in expl_pairs.values()]
    out = {
        'source': str(crosscheck),
        'note': 'multi-LLM cross-validation, not blind human annotation; recomputed from saved records',
        'per_judge': per_judge,
        'claims_pairwise': claim_pairs,
        'explanations_pairwise': expl_pairs,
        'claims_kappa_range': [min(claim_kappas), max(claim_kappas)],
        'explanations_kappa_range': [min(expl_kappas), max(expl_kappas)],
        'common_all_judges': {
            'items': len(common),
            'flagged_by_judge': {j: counts[j] for j in judges},
            'severity_order': severity,
            'severity_counts': [counts[j] for j in severity],
            'threshold_consistent_items': threshold_consistent,
            'union_flagged_items': union_flagged,
            'unanimous_flagged_items': unanimous,
            'majority_flagged_items': majority,
            'patterns_in_severity_order': {''.join('T' if b else 'F' for b in k): v
                                           for k, v in sorted(patterns.items(), key=lambda kv: -kv[1])},
            'proxy_flagged_items': proxy_counts['flagged'],
            'proxy_both_flagged': proxy_counts['both_flagged'],
        },
        'claim_extraction': {
            name: {'spans': v['annotator_spans'], 'matched': v['matched'], 'audited': v['audited_claims'],
                   'recall': v['recall'], 'precision': v['precision']}
            for name, v in summary['extract'].items() if v.get('valid_explanations')},
        'panels': {'gemini_2': summary['explanations']['gemini_panel_all'],
                   'all_4': summary['explanations']['panel']},
    }
    return out


def fmt(k):
    if k < 0:
        return '$-$' + f'{-k:.3f}'
    return f'{k:.3f}'


def tex(out):
    """Pairwise Cohen kappa matrix: claims above the diagonal, explanations below."""
    judges = list(out['per_judge'])
    lines = [r'\begin{tabular}{@{}lrrrr@{}}', r'\toprule',
             'Judge & ' + ' & '.join(SHORT[j] for j in judges) + r' \\', r'\midrule']
    for i, a in enumerate(judges):
        cells = []
        for k, b in enumerate(judges):
            if i == k:
                cells.append('--')
            elif i < k:
                key = f'{a}|{b}'
                cells.append(fmt(out['claims_pairwise'][key]['kappa']))
            else:
                key = f'{b}|{a}'
                cells.append(fmt(out['explanations_pairwise'][key]['kappa']))
        lines.append(f'{a} & ' + ' & '.join(cells) + r' \\')
    lines += [r'\bottomrule', r'\end{tabular}']
    return '\n'.join(lines) + '\n'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--crosscheck', type=Path, default=HERE/'results/model-crosscheck')
    ap.add_argument('--out', type=Path, help='write the JSON summary here')
    ap.add_argument('--tex', type=Path, help='write the LaTeX tabular here')
    a = ap.parse_args()
    out = analyse(a.crosscheck)
    text = json.dumps(out, indent=1, ensure_ascii=False) + '\n'
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(text)
    else:
        print(text, end='')
    if a.tex:
        a.tex.write_text(tex(out))


if __name__ == '__main__':
    main()
