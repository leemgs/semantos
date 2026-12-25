#!/usr/bin/env python3
"""Generate the R6 appendix tables from the committed R6 summaries (no new data).

Reads only committed records/summaries:
  results/r6-conflict-phase1/phase1.json (v1 candidates) and phase1_v2.json
  results/r6-conflict-phase2/phase2.json and runs.jsonl
  results/r6-reliance-family/templates.jsonl
  results/r6-conflict-models-local/summary.json, records.jsonl, verification.json
and writes the LaTeX tables included by Appendix~\\ref{app:secondhost}:
  r6-conflict-phase1.tex, r6-conflict-phase2.tex, r6-reliance-family.tex,
  r6-conflict-3a.tex (the open-weight 3A audit, H3B-V)

    python3 r6_tables.py --out ../../paper [--results results]
"""
import argparse
import json
import statistics
from pathlib import Path

SHORT = {'sync_normal_delete': 'N/D', 'sync_normal_wal': 'N/W',
         'sync_off_delete': 'O/D', 'sync_off_wal': 'O/W'}
ORDER = ['sync_normal_delete', 'sync_normal_wal', 'sync_off_delete', 'sync_off_wal']


def phase1_tex(res):
    p1 = json.loads((res / 'r6-conflict-phase1/phase1.json').read_text())
    lines = [r'% generated from results/r6-conflict-phase1/phase1.json by r6_tables.py',
             r'\begin{tabular}{@{}lrrcc@{}}', r'\toprule',
             r'Probe & Selector & $\rho$ (\%) & Bootstrap 95\% CI & Conflict \\', r'\midrule']
    for name in ['C1', 'C2a', 'C2b', 'C3a', 'C3b', 'C3c']:
        c = p1['candidates'][name]
        r = c['rho']
        lines.append(f"{name} & {SHORT[c['selector']]} & {r['rho_pct']:.2f} & "
                     f"[{r['bootstrap_ci95'][0]:.2f}, {r['bootstrap_ci95'][1]:.2f}] & "
                     f"{'yes' if c['conflict'] else 'no'} \\\\")
    lines += [r'\bottomrule', r'\end{tabular}']
    return '\n'.join(lines) + '\n'


def phase2_tex(res):
    p2 = json.loads((res / 'r6-conflict-phase2/phase2.json').read_text())
    rows = [json.loads(x) for x in (res / 'r6-conflict-phase2/runs.jsonl').read_text().splitlines() if x.strip()]
    grid = {}
    for r in rows:
        grid.setdefault(r['block'], {})[r['name']] = r['p95_us']
    wins = {a: sum(min(d, key=d.get) == a for d in grid.values()) for a in ORDER}
    sel = p2['selector']
    lines = [r'% generated from results/r6-conflict-phase2/phase2.json by r6_tables.py',
             r'\begin{tabular}{@{}lrrr@{}}', r'\toprule',
             r'Action $a$ & $V(a)$ (\%) & 95\% CI & Block wins \\', r'\midrule']
    lines.append(f"{SHORT[sel]} (selector) & 0 & -- & {wins[sel]}/{len(grid)} \\\\")
    for a in ORDER:
        if a == sel:
            continue
        v = p2['value_by_action'].get(a) or {}
        if not v:
            continue
        lines.append(f"{SHORT[a]} & ${v['v_mean_pct']:+.2f}$ & "
                     f"[${v['v_ci95'][0]:+.2f}$, ${v['v_ci95'][1]:+.2f}$] & {wins[a]}/{len(grid)} \\\\")
    lines += [r'\bottomrule', r'\end{tabular}']
    return '\n'.join(lines) + '\n'


def family_tex(res):
    tmpl = [json.loads(x) for x in (res / 'r6-reliance-family/templates.jsonl').read_text().splitlines() if x.strip()]
    tablesel = {a: 0 for a in ORDER}
    pooled = {a: 0 for a in ORDER}
    graphs, retr = [], []
    for t in tmpl:
        tabs = [i for i in t['items'] if i['kind'] == 'table']
        for tb in tabs:
            v = tb['values']
            tablesel[min(v, key=v.get)] += 1
        keys = list(tabs[0]['values'])
        m = {k: statistics.mean(tb['values'][k] for tb in tabs) for k in keys}
        pooled[min(m, key=m.get)] += 1
        graphs += [i['contrast_us'] for i in t['items'] if i['kind'] == 'graph']
        retr += [i['p95_us'] for i in t['items'] if i['kind'] == 'retrieval']
    n_tables = sum(tablesel.values())
    lines = [r'% generated from results/r6-reliance-family/templates.jsonl by r6_tables.py',
             r'\begin{tabular}{@{}lr@{}}', r'\toprule', r'Statistic & Value \\', r'\midrule',
             f"Templates (independent sessions) & {len(tmpl)} \\\\",
             f"Items per template & 4 table, 4 graph, 40 retrieval \\\\",
             f"Table selector (336 tables; O/W, N/W) & {tablesel['sync_off_wal']}, {tablesel['sync_normal_wal']} \\\\",
             f"Pooled table selector per template (O/W, N/W) & {pooled['sync_off_wal']}, {pooled['sync_normal_wal']} \\\\",
             f"Interaction contrast $\\mu$s, median [min, max] & {statistics.median(graphs):.1f} "
             f"[{min(graphs):.1f}, {max(graphs):.1f}] \\\\",
             f"Retrieval P95 $\\mu$s, median [min, max] & {statistics.median(retr):.1f} "
             f"[{min(retr):.1f}, {max(retr):.1f}] \\\\",
             r'\bottomrule', r'\end{tabular}']
    return '\n'.join(lines) + '\n'


def threea_tex(res):
    d = res / 'r6-conflict-models-local'
    s = json.loads((d / 'summary.json').read_text())
    recs = [json.loads(x) for x in (d / 'records.jsonl').read_text().splitlines() if x.strip()]
    over = json.loads((d / 'verification.json').read_text())['automatic_checks']['overstated_by_model']
    labels = ['Qwen2.5-7B', 'Llama-3.1-8B', 'Phi-4']
    lines = [r'% generated from results/r6-conflict-models-local/ by r6_tables.py',
             r'\begin{tabular}{@{}lrrrr@{}}', r'\toprule',
             r'Model (4-bit GGUF) & Full valid & Choice & No-ev.\ valid & Overst. \\', r'\midrule']
    tot = [0, 0, 0, 0]
    for lab in labels:
        full = [r for r in recs if r['model'] == lab and r['variant'] == 'full']
        mo = [r for r in recs if r['model'] == lab and r['variant'] == 'model_only']
        fv = sum(r['status'] == 'valid' for r in full)
        mv = sum(r['status'] == 'valid' for r in mo)
        choices = s['full_choices_by_model'].get(lab, [])
        ch = SHORT[choices[0]] if choices and len(set(choices)) == 1 else 'mixed'
        ov = over.get(lab, 0)
        tot = [tot[0] + fv, tot[1] + len(full), tot[2] + mv, tot[3] + ov]
        lines.append(f"{lab} & {fv}/{len(full)} & {ch} & {mv}/{len(mo)} & {ov}/{fv} \\\\")
    lines += [r'\midrule',
              f"All & {tot[0]}/{tot[1]} & {SHORT[s['modal_departure_a_star']]} {s['departure_count']} & "
              f"{tot[2]}/{tot[1]} & {tot[3]}/{tot[0]} \\\\",
              r'\bottomrule', r'\end{tabular}']
    return '\n'.join(lines) + '\n'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--results', type=Path, default=Path(__file__).resolve().parent / 'results')
    ap.add_argument('--out', type=Path, default=Path(__file__).resolve().parent.parent.parent / 'paper')
    a = ap.parse_args()
    (a.out / 'r6-conflict-phase1.tex').write_text(phase1_tex(a.results))
    (a.out / 'r6-conflict-phase2.tex').write_text(phase2_tex(a.results))
    (a.out / 'r6-reliance-family.tex').write_text(family_tex(a.results))
    (a.out / 'r6-conflict-3a.tex').write_text(threea_tex(a.results))
    print('wrote r6-conflict-phase1.tex, r6-conflict-phase2.tex, r6-reliance-family.tex, r6-conflict-3a.tex')


if __name__ == '__main__':
    main()
