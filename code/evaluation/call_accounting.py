#!/usr/bin/env python3
"""Account for the calls of the main ten-model audit (Table 2 and Appendix C).

Reads the per-model records written by model_audit.py and writes the LaTeX
tabular used in Appendix C (paper/call-accounting.tex) plus a JSON summary.
No new call, label or measurement is made: every count is read from the saved
records.

The main audit has 250 calls: four input variants (full context, no graph, no
retrieval, no evidence) for ten models and five seeds (10 x 5 x 4 = 200), plus
cited and matched-uncited deletion for the five models whose answers leave a
same-kind uncited control (5 x 5 x 2 = 50). The other five models made no
deletion call. 249 calls are schema-valid; the one invalid call is Qwen3-235B
cited deletion at seed 4089 (response truncated at the output-token limit).

    python3 call_accounting.py --results results --out call-accounting.json --tex call-accounting.tex
"""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

LOCAL = ['qwen2.5-7b', 'llama3.1-8b', 'qwen2.5-14b', 'phi-4']
HOSTED = ['api-llama3.3-70b', 'api-qwen3-235b', 'api-deepseek-v3.2',
          'api-nemotron3-ultra-550b', 'api-gemini-3.8-flash', 'api-gemini-3.1-pro']
VARIANTS = [('full', 'Full context'), ('no_graph', 'No graph'),
            ('no_retrieval', 'No retrieval'), ('model_only', 'No evidence'),
            ('delete_cited', 'Cited deletion'), ('delete_uncited', 'Matched-uncited deletion')]
# 'faithfulness' records are derived deletion-probe statuses, not calls.


def count(results):
    per = {}
    for m in LOCAL + HOSTED:
        records = json.loads((results / f'model-audit-{m}' / 'records.json').read_text())
        calls = [r for r in records if r['variant'] in dict(VARIANTS)]
        per[m] = {}
        for v, _ in VARIANTS:
            rows = [r for r in calls if r['variant'] == v]
            per[m][v] = {'calls': len(rows), 'valid': sum(r['status'] == 'valid' for r in rows)}
    return per


def summarise(per):
    rows = {}
    for v, _ in VARIANTS:
        local = [m for m in LOCAL]
        hosted = [m for m in HOSTED]
        rows[v] = {
            'local_calls': sum(per[m][v]['calls'] for m in local),
            'hosted_calls': sum(per[m][v]['calls'] for m in hosted),
            'calls': sum(per[m][v]['calls'] for m in local + hosted),
            'valid': sum(per[m][v]['valid'] for m in local + hosted),
        }
    out = {
        'note': ('250 main-audit calls: four input variants for ten models x five seeds (200) '
                 'plus cited and matched-uncited deletion for the five models with a same-kind '
                 'uncited control (5 x 5 x 2 = 50); 249 schema-valid; the other five models '
                 'made no deletion call'),
        'rows': rows,
        'totals': {
            'local_calls': sum(r['local_calls'] for r in rows.values()),
            'hosted_calls': sum(r['hosted_calls'] for r in rows.values()),
            'calls': sum(r['calls'] for r in rows.values()),
            'valid': sum(r['valid'] for r in rows.values()),
        },
        'per_model': per,
        'deletion_models': {
            'local': [m for m in LOCAL if per[m]['delete_cited']['calls'] or per[m]['delete_uncited']['calls']],
            'hosted': [m for m in HOSTED if per[m]['delete_cited']['calls'] or per[m]['delete_uncited']['calls']],
        },
    }
    return out


def tex(out):
    r = out['rows']
    lines = [r'\begin{tabular}{@{}lrrrr@{}}', r'\toprule',
             r'Condition & Local & Hosted & Calls & Valid \\', r'\midrule']
    for v, label in VARIANTS:
        x = r[v]
        lines.append(f"{label} & {x['local_calls']} & {x['hosted_calls']} & {x['calls']} & {x['valid']} \\\\")
    t = out['totals']
    lines += [r'\midrule',
              f"\\textit{{Total}} & \\textit{{{t['local_calls']}}} & \\textit{{{t['hosted_calls']}}} & "
              f"\\textit{{{t['calls']}}} & \\textit{{{t['valid']}}} \\\\",
              r'\bottomrule', r'\end{tabular}']
    return '\n'.join(lines) + '\n'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--results', type=Path, default=HERE / 'results')
    ap.add_argument('--out', type=Path)
    ap.add_argument('--tex', type=Path)
    a = ap.parse_args()
    out = summarise(count(a.results))
    text = json.dumps(out, indent=1, ensure_ascii=False) + '\n'
    if a.out:
        a.out.write_text(text)
    else:
        print(text, end='')
    if a.tex:
        a.tex.write_text(tex(out))


if __name__ == '__main__':
    main()
