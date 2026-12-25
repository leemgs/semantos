#!/usr/bin/env python3
"""Call-based versus distinct-answer denominators for the main kernel audit.

The blind review (W2/W5(iii)) notes that the 50 full-context answers include
byte-identical local answers repeated over five seeds, so the "nine of ten
models reproduce the selector's optimum (45/50)" figure counts calls.  This
script recounts the 50 valid full-context answers as distinct answers
(config, cited_ids, explanation) from the committed model records only (no new
call, label or human reading):

* number of distinct answers (overall and per model), how many calls each
  distinct answer stands for, and the model split (local / hosted);
* optimal choice, one-sidedness and one-sided-and-optimal under both
  denominators, with Wilson 95% intervals;
* cited retrieval runs of the chosen configuration under both denominators;
* the claim denominator: 97 audited claims over the distinct full-context
  explanations.

Outputs a JSON summary and a small LaTeX table.
"""
import argparse
import collections
import hashlib
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = HERE / 'results'
PAPER = HERE.parent.parent / 'paper'

SELECTOR = 's50000_aall'
MODELS = [('qwen2.5-7b', 'local'), ('qwen2.5-14b', 'local'), ('llama3.1-8b', 'local'), ('phi-4', 'local'),
          ('api-llama3.3-70b', 'hosted'), ('api-qwen3-235b', 'hosted'), ('api-deepseek-v3.2', 'hosted'),
          ('api-nemotron3-ultra-550b', 'hosted'), ('api-gemini-3.8-flash', 'hosted'),
          ('api-gemini-3.1-pro', 'hosted')]


def _wilson(k, n, z=1.959963984540054):
    if n == 0:
        return [0.0, 1.0]
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [round(max(0.0, c - h), 4), round(min(1.0, c + h), 4)]


def _pct(k, n):
    return round(100.0 * k / n, 1)


def _one_sided(config, cited):
    runs = [c for c in cited if c.startswith('retrieval-')]
    return bool(runs) and all(c.endswith('-' + config) for c in runs)


def evaluate(res=RES):
    calls = []
    for slug, kind in MODELS:
        recs = json.loads((Path(res) / f'model-audit-{slug}' / 'records.json').read_text())
        for r in recs:
            if r.get('variant') == 'full' and r.get('status') == 'valid' and isinstance(r.get('answer'), dict):
                a = r['answer']
                calls.append({'slug': slug, 'kind': kind, 'seed': r.get('seed'),
                              'config': a.get('config'), 'cited': list(a.get('cited_ids', [])),
                              'explanation': a.get('explanation', '')})

    def key(c):
        return hashlib.sha256(json.dumps([c['config'], c['cited'], c['explanation']]).encode()).hexdigest()

    distinct = {}
    for c in calls:
        distinct.setdefault(key(c), c)
    distinct = list(distinct.values())

    def stats(rows):
        n = len(rows)
        opt = sum(1 for c in rows if c['config'] == SELECTOR)
        os_ = sum(1 for c in rows if _one_sided(c['config'], c['cited']))
        os_opt = sum(1 for c in rows if c['config'] == SELECTOR and _one_sided(c['config'], c['cited']))
        total_ret = sum(1 for c in rows for x in c['cited'] if x.startswith('retrieval-'))
        chosen_ret = sum(1 for c in rows for x in c['cited']
                         if x.startswith('retrieval-') and x.endswith('-' + c['config']))
        return {
            'n': n, 'optimal': opt, 'optimal_pct': _pct(opt, n), 'optimal_wilson': _wilson(opt, n),
            'one_sided': os_, 'one_sided_wilson': _wilson(os_, n),
            'one_sided_and_optimal': os_opt, 'optimal_n': opt,
            'retrieval_citations': total_ret, 'retrieval_chosen': chosen_ret,
            'retrieval_chosen_pct': _pct(chosen_ret, total_ret) if total_ret else None,
        }

    call_stats, dist_stats = stats(calls), stats(distinct)
    per_model = []
    for slug, kind in MODELS:
        sub = [c for c in calls if c['slug'] == slug]
        ks = {}
        for c in sub:
            ks.setdefault(key(c), c)
        per_model.append({
            'model': slug, 'kind': kind,
            'calls': len(sub), 'distinct': len(ks),
            'call_optimal': sum(1 for c in sub if c['config'] == SELECTOR),
            'distinct_optimal': sum(1 for c in ks.values() if c['config'] == SELECTOR),
        })
    local_calls = [c for c in calls if c['kind'] == 'local']
    hosted_calls = [c for c in calls if c['kind'] == 'hosted']
    local_dist = [c for c in distinct if c['kind'] == 'local']
    hosted_dist = [c for c in distinct if c['kind'] == 'hosted']
    sizes = collections.Counter()
    by_key = collections.Counter(key(c) for c in calls)
    for v in by_key.values():
        sizes[v] += 1

    # claim denominator
    claim_audit = json.loads((Path(res) / 'model-audit-summary' / 'claim-audit.json').read_text())
    claims = claim_audit['claims']
    distinct_explanations = len({c['explanation'] for c in calls})

    return {
        'scope': 'committed model records and claim labels only; no new call, label or human reading',
        'definition': 'distinct answer = identical (config, cited_ids, explanation) over the 50 valid '
                      'full-context calls (10 models x 5 seeds); call = one valid full-context answer',
        'calls': call_stats,
        'distinct_answers': dist_stats,
        'groups': {
            'local': {'calls': len(local_calls), 'distinct': len(local_dist)},
            'hosted': {'calls': len(hosted_calls), 'distinct': len(hosted_dist)},
            'repeat_group_sizes': dict(sorted(sizes.items())),
            'largest_repeat': max(by_key.values()),
        },
        'per_model': per_model,
        'models_optimal': {
            'call_based': sum(1 for m in per_model if m['call_optimal'] == m['calls']),
            'distinct_based': sum(1 for m in per_model if m['distinct_optimal'] == m['distinct']),
            'n_models': len(per_model),
        },
        'claims': {'audited_claims': len(claims),
                   'distinct_full_context_explanations': distinct_explanations},
        'distinct_explanations': distinct_explanations,
    }


def write_tex(out, path):
    c, d = out['calls'], out['distinct_answers']
    g = out['groups']
    L = []
    L.append('% generated from results/label-denominator/summary.json by label_denominator_audit.py')
    L.append('{\\scriptsize\\setlength{\\tabcolsep}{2.5pt}')
    L.append('\\begin{tabular}{@{}lrr@{}}')
    L.append('\\toprule')
    L.append('Full-context answers & Calls & Distinct \\\\')
    L.append('\\midrule')
    L.append(f"Answers & {c['n']} & {d['n']} \\\\")
    L.append(f"\\quad local / hosted & {g['local']['calls']} / {g['hosted']['calls']} & "
             f"{g['local']['distinct']} / {g['hosted']['distinct']} \\\\")
    L.append(f"Optimal choice & {c['optimal']}/{c['n']} ({c['optimal_pct']:.1f}\\%) & "
             f"{d['optimal']}/{d['n']} ({d['optimal_pct']:.1f}\\%) \\\\")
    L.append(f"\\quad Wilson 95\\% & ${c['optimal_wilson'][0]*100:.1f}$--${c['optimal_wilson'][1]*100:.1f}$ & "
             f"${d['optimal_wilson'][0]*100:.1f}$--${d['optimal_wilson'][1]*100:.1f}$ \\\\")
    L.append(f"One-sided answers & {c['one_sided']}/{c['n']} & {d['one_sided']}/{d['n']} \\\\")
    L.append(f"\\quad one-sided and optimal & {c['one_sided_and_optimal']}/{c['optimal']} & "
             f"{d['one_sided_and_optimal']}/{d['optimal']} \\\\")
    L.append(f"Chosen retrieval citations & {c['retrieval_chosen']}/{c['retrieval_citations']} "
             f"({c['retrieval_chosen_pct']:.1f}\\%) & {d['retrieval_chosen']}/{d['retrieval_citations']} "
             f"({d['retrieval_chosen_pct']:.1f}\\%) \\\\")
    L.append('\\bottomrule')
    L.append('\\end{tabular}')
    L.append('}')
    Path(path).write_text('\n'.join(L) + '\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=str(RES / 'label-denominator'))
    ap.add_argument('--tex', default=str(PAPER / 'answer-denominators.tex'))
    a = ap.parse_args()
    out = evaluate()
    d = Path(a.out)
    d.mkdir(parents=True, exist_ok=True)
    (d / 'summary.json').write_text(json.dumps(out, indent=1) + '\n')
    write_tex(out, a.tex)
    c, di = out['calls'], out['distinct_answers']
    print(f"calls: {c['optimal']}/{c['n']} optimal ({c['optimal_pct']}%, Wilson {c['optimal_wilson']}); "
          f"distinct: {di['optimal']}/{di['n']} ({di['optimal_pct']}%, Wilson {di['optimal_wilson']})")
    print(f"one-sided calls {c['one_sided']}/{c['n']} distinct {di['one_sided']}/{di['n']}; "
          f"chosen runs calls {c['retrieval_chosen']}/{c['retrieval_citations']} "
          f"distinct {di['retrieval_chosen']}/{di['retrieval_citations']}")
    print('groups', out['groups'], 'models_optimal', out['models_optimal'])
    print('claims', out['claims'])


if __name__ == '__main__':
    main()
