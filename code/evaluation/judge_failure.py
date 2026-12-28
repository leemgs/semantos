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

    # the proxy flags on the same items, and the bracket they leave against the judges' flags
    import model_crosscheck as mc
    old_res = mc.RES
    mc.RES = crosscheck.parent
    try:
        items, _ = mc.explanation_items()
    finally:
        mc.RES = old_res
    proxy = {it['id']: bool(it['proxy_flag']) for it in items}
    strict = severity[0]
    strict_set = {i for i in common if flags[strict][i]}
    union_set = {i for i in common if any(flags[j][i] for j in judges)}
    unanimous_set = {i for i in common if all(flags[j][i] for j in judges)}
    majority_set = {i for i in common if sum(flags[j][i] for j in judges) * 2 > len(judges)}
    proxy_set = {i for i in common if proxy[i]}
    gem = [j for j in judges if j.startswith('Gemini')]
    gem_flags = {j: {i: bool(latest[(j, 'explanations', i)]['contains_misstatement'])
                     for i in explained_items(latest, j)} for j in gem}
    gem_common = sorted(set(gem_flags[gem[0]]) & set(gem_flags[gem[1]]))
    gem_union = {i for i in gem_common if gem_flags[gem[0]][i] or gem_flags[gem[1]][i]}
    gem_both = {i for i in gem_common if gem_flags[gem[0]][i] and gem_flags[gem[1]][i]}
    gem_proxy = {i for i in gem_common if proxy[i]}
    g31 = 'Gemini-3.1-Flash-Lite'
    all_items = set(gem_flags[g31])
    envelope = {
        'common_items': len(common),
        'strictest_judge': strict,
        'strictest_flagged': len(strict_set),
        'union_flagged': len(union_set),
        'unanimous_flagged': len(unanimous_set),
        'majority_flagged': len(majority_set),
        'proxy_flagged': len(proxy_set),
        'proxy_in_union': len(proxy_set & union_set),
        'proxy_not_in_union': len(proxy_set - union_set),
        'union_not_proxy': len(union_set - proxy_set),
        'strictest_and_proxy': len(strict_set & proxy_set),
        'strictest_not_proxy': len(strict_set - proxy_set),
        'proxy_not_strictest': len(proxy_set - strict_set),
        'unanimous_not_proxy': len(unanimous_set - proxy_set),
        'majority_not_proxy': len(majority_set - proxy_set),
        'gemini_pair': {
            'items': len(gem_common),
            'flagged': [sum(gem_flags[j][i] for i in gem_common) for j in gem],
            'both_flagged': len(gem_both), 'union_flagged': len(gem_union),
            'proxy_flagged': len(gem_proxy), 'union_not_proxy': len(gem_union - gem_proxy),
            'proxy_not_union': len(gem_proxy - gem_union),
        },
        'gemini_3_1_all': {
            'items': len(all_items),
            'flagged': sum(gem_flags[g31][i] for i in all_items),
            'proxy_flagged': sum(proxy[i] for i in all_items),
        },
    }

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
        'envelope': envelope,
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


def tex_envelope(out):
    """Flag counts of the judges against the automatic proxy: the envelope table."""
    e, g, a = out['envelope'], out['envelope']['gemini_pair'], out['envelope']['gemini_3_1_all']

    def pct(k, n):
        return f'{round(100 * k / n)}\\%'

    sev = ' / '.join(str(x) for x in out['common_all_judges']['severity_counts'])
    gem = ' / '.join(str(x) for x in g['flagged'])
    rows = [
        f"All four judges & {e['common_items']} & {sev} & {e['union_flagged']} ({pct(e['union_flagged'], e['common_items'])}) & {e['proxy_flagged']} ({pct(e['proxy_flagged'], e['common_items'])}) \\\\",
        f"Two Gemini judges & {g['items']} & {gem} & {g['union_flagged']} ({pct(g['union_flagged'], g['items'])}) & {g['proxy_flagged']} ({pct(g['proxy_flagged'], g['items'])}) \\\\",
        f"Gemini-3.1-Flash-Lite & {a['items']} & {a['flagged']} ({pct(a['flagged'], a['items'])}) & -- & {a['proxy_flagged']} ({pct(a['proxy_flagged'], a['items'])}) \\\\",
    ]
    lines = [r'\begin{tabular}{@{}lrrrr@{}}', r'\toprule',
             r'Set & Items & Flags per judge & Union & Proxy \\', r'\midrule', *rows,
             r'\bottomrule', r'\end{tabular}']
    return '\n'.join(lines) + '\n'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--crosscheck', type=Path, default=HERE/'results/model-crosscheck')
    ap.add_argument('--out', type=Path, help='write the JSON summary here')
    ap.add_argument('--tex', type=Path, help='write the LaTeX tabular here')
    ap.add_argument('--envelope-tex', type=Path, help='write the judge-flag envelope table here')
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
    if a.envelope_tex:
        a.envelope_tex.write_text(tex_envelope(out))


if __name__ == '__main__':
    main()
