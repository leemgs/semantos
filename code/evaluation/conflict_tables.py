#!/usr/bin/env python3
"""Generate the R6 appendix tables from the committed R6 summaries (no new data).

Reads only committed records/summaries:
  results/conflict-phase1/phase1.json (v1 candidates) and phase1_v2.json
  results/conflict-phase2/phase2.json and runs.jsonl
  results/reliance-family/templates.jsonl
  results/conflict-models-local/summary.json, records.jsonl, verification.json
  results/conflict-models-kexaone/summary.json, summary_kexaone.json
  results/reliance-family-kexaone-pilot/summary.json
  results/reliance-run-local/summary.json (open-weight 3B matched deletion, H3B)
and writes the LaTeX tables included by Appendix~\\ref{app:secondhost}:
  conflict-phase1.tex, conflict-phase2.tex, reliance-family.tex,
  conflict-3a.tex (the open-weight 3A audit, H3B-V),
  conflict-3a-kexaone.tex (the free-API fourth-family 3A audit),
  reliance-3b-kexaone.tex (the family-level deletion pilot) and
  reliance-3b-local.tex (the $0 open-weight 3B matched-deletion substitute)

    python3 conflict_tables.py --out ../../paper [--results results]
"""
import argparse
import json
import statistics
from pathlib import Path

SHORT = {'sync_normal_delete': 'N/D', 'sync_normal_wal': 'N/W',
         'sync_off_delete': 'O/D', 'sync_off_wal': 'O/W'}
ORDER = ['sync_normal_delete', 'sync_normal_wal', 'sync_off_delete', 'sync_off_wal']


def phase1_tex(res):
    p1 = json.loads((res / 'conflict-phase1/phase1.json').read_text())
    lines = [r'% generated from results/conflict-phase1/phase1.json by conflict_tables.py',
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
    p2 = json.loads((res / 'conflict-phase2/phase2.json').read_text())
    rows = [json.loads(x) for x in (res / 'conflict-phase2/runs.jsonl').read_text().splitlines() if x.strip()]
    grid = {}
    for r in rows:
        grid.setdefault(r['block'], {})[r['name']] = r['p95_us']
    wins = {a: sum(min(d, key=d.get) == a for d in grid.values()) for a in ORDER}
    sel = p2['selector']
    lines = [r'% generated from results/conflict-phase2/phase2.json by conflict_tables.py',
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
    tmpl = [json.loads(x) for x in (res / 'reliance-family/templates.jsonl').read_text().splitlines() if x.strip()]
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
    lines = [r'% generated from results/reliance-family/templates.jsonl by conflict_tables.py',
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
    d = res / 'conflict-models-local'
    s = json.loads((d / 'summary.json').read_text())
    recs = [json.loads(x) for x in (d / 'records.jsonl').read_text().splitlines() if x.strip()]
    over = json.loads((d / 'verification.json').read_text())['automatic_checks']['overstated_by_model']
    labels = ['Qwen2.5-7B', 'Llama-3.1-8B', 'Phi-4']
    lines = [r'% generated from results/conflict-models-local/ by conflict_tables.py',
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


def threea_kexaone_tex(res):
    d = res / 'conflict-models-kexaone'
    s = json.loads((d / 'summary.json').read_text())
    sk = json.loads((d / 'summary_kexaone.json').read_text())
    choice = [a for a, n in s['full_choice_counts'].items() if n]
    full_valid = s['n_full_valid']
    mo_valid = sk['status_counts'].get('model_only|valid', 0)
    ac = sk['automatic_checks']
    lines = [r'% generated from results/conflict-models-kexaone/ by conflict_tables.py',
             r'\begin{tabular}{@{}lrrrrr@{}}', r'\toprule',
             r'Model (free API) & Full valid & Choice & No-ev.\ valid & Overst. & Unsup. \\', r'\midrule',
             f"K-EXAONE & {full_valid}/5 & {SHORT[choice[0]]} & {mo_valid}/5 & "
             f"{ac['overstated_explanations']}/{full_valid} & {ac['explanations_with_unsupported_numbers']}/{full_valid} \\\\",
             r'\bottomrule', r'\end{tabular}']
    return '\n'.join(lines) + '\n'


def threeb_kexaone_tex(res):
    d = res / 'reliance-family-kexaone-pilot'
    s = json.loads((d / 'summary.json').read_text())
    fc = s['full_choice_counts']
    n_full = s['full_valid_n']
    lines = [r'% generated from results/reliance-family-kexaone-pilot/ by conflict_tables.py',
             r'\begin{tabular}{@{}lrrrrl@{}}', r'\toprule',
             r'Arm & Pairs & Changed & Rate & Wilson 95\% & Choices O/W, N/W \\', r'\midrule',
             f"Full evidence & {n_full} & -- & -- & -- & "
             f"{fc.get('sync_off_wal', 0)}, {fc.get('sync_normal_wal', 0)} \\\\",
             r'\midrule']
    for arm, label in (('drop_table', 'Drop table'), ('drop_graph', 'Drop graph'), ('drop_retrieval', 'Drop retrieval')):
        a = s['per_arm_vs_full'][arm]
        cc = a['choice_counts']
        lo, hi = (100 * x + 1e-9 for x in a['wilson_ci95'])
        lines.append(f"{label} & {a['n_pairs_valid']} & {a['changed']} & {100 * a['change_rate'] + 1e-9:.1f}\\% & "
                     f"{lo:.1f}--{hi:.1f}\\% & {cc.get('sync_off_wal', 0)}, {cc.get('sync_normal_wal', 0)} \\\\")
    lines += [r'\bottomrule', r'\end{tabular}']
    return '\n'.join(lines) + '\n'


def threeb_local_tex(res):
    d = res / 'reliance-run-local'
    s = json.loads((d / 'summary.json').read_text())

    def sgn(x):
        return ('%+.2f' % x) if x else '0.00'

    def pval(x):
        return '1.0' if x == 1 else ('%.5f' % x).rstrip('0').rstrip('.')

    lines = [r'% generated from results/reliance-run-local/summary.json by conflict_tables.py',
             r'\begin{tabular}{@{}lrrrrrrrr@{}}', r'\toprule',
             r'Model (4-bit GGUF) & Est. & $a$ & $b$ & Both & Neither & $\delta$ [95\% CI] & $p$ & $p_{\mathrm{Holm}}$ \\',
             r'\midrule']
    est = 0
    for lab in s['models']:
        m = s['per_model'][lab]
        est += m['estimable']
        ci = m['delta_ci95_bootstrap']
        lines.append(f"{lab} & {m['estimable']}/84 & {m['cited_only']} & {m['uncited_only']} & {m['both']} & "
                     f"{m['neither']} & ${sgn(m['delta'])}$ $[{sgn(ci[0])}, {sgn(ci[1])}]$ & "
                     f"{pval(m['exact_two_sided_mcnemar_p'])} & {pval(m['p_holm'])} \\\\")
    p = s['pooled_descriptive']
    lines += [r'\midrule',
              f"Pooled (descriptive) & {est}/252 & {p['cited_only']} & {p['uncited_only']} & {p['both']} & "
              f"{p['neither']} & -- & {pval(p['exact_two_sided_mcnemar_p'])} & -- \\\\",
              r'\bottomrule', r'\end{tabular}']
    return '\n'.join(lines) + '\n'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--results', type=Path, default=Path(__file__).resolve().parent / 'results')
    ap.add_argument('--out', type=Path, default=Path(__file__).resolve().parent.parent.parent / 'paper')
    a = ap.parse_args()
    (a.out / 'conflict-phase1.tex').write_text(phase1_tex(a.results))
    (a.out / 'conflict-phase2.tex').write_text(phase2_tex(a.results))
    (a.out / 'reliance-family.tex').write_text(family_tex(a.results))
    (a.out / 'conflict-3a.tex').write_text(threea_tex(a.results))
    (a.out / 'conflict-3a-kexaone.tex').write_text(threea_kexaone_tex(a.results))
    (a.out / 'reliance-3b-kexaone.tex').write_text(threeb_kexaone_tex(a.results))
    (a.out / 'reliance-3b-local.tex').write_text(threeb_local_tex(a.results))
    print('wrote conflict-phase1.tex, conflict-phase2.tex, reliance-family.tex, conflict-3a.tex, '
          'conflict-3a-kexaone.tex, reliance-3b-kexaone.tex, reliance-3b-local.tex')


if __name__ == '__main__':
    main()
