#!/usr/bin/env python3
"""Minimum detectable effect (MDE) and required sample size for reliance.

The main audit's matched-deletion reliance test is non-estimable for 5 of 10
models and its remaining design is underpowered (n=5 seeds per model; the
smallest attainable two-sided exact McNemar p is 0.0625).  This script turns
that statement into MDE and sample-size numbers, recomputed from the committed
reliance summaries and family records only (no new model call, label or human
reading):

* the exact two-sided McNemar MDE at 80% power for the realized design
  (5 seeds per model; 24 pooled estimable seeds; 13 explanation units), both
  as measured (clustered, ICC 1.0, design effect 4.8 -> effective n 5) and
  under the counterfactual of independent pairs;
* the number of independent paired items needed for 80% power at the observed
  descriptive effect (5/24 = 20.8%) and the pre-registered grid of effects;
* the 84-template reliance evidence family (84 independent templates; 4 table
  and 4 graph items; citation cap 6): its MDE at a 10% uncited-change rate,
  and what the 12-template family-level pilot says about estimability (answers
  that cite all four table items leave no same-kind uncited control);
* the non-estimability structure of the frozen kernel evidence (one table and
  one graph item).

MDE(delta) is the smallest reliance effect delta = P(change under cited
deletion) - P(change under matched uncited deletion) whose exact power reaches
80% at two-sided alpha = 0.05; power is the exact McNemar power of
``claim_reliance_power.py`` (binomial over discordant pairs).
"""
import argparse
import json
from pathlib import Path

import claim_reliance_power as crp

HERE = Path(__file__).resolve().parent
RES = HERE / 'results'
PAPER = HERE.parent.parent / 'paper'
ALPHA = 0.05
TARGET = 0.80
EFFECT_GRID = [0.05, 0.10, 0.15, 0.20, 0.25, 0.30]


def mde_for_n(n, p01):
    """Smallest delta with exact power >= 80% at n pairs and uncited rate p01."""
    for i in range(1, 1000):
        d = round(i / 1000, 4)
        if d + 2 * p01 >= 1:
            break
        if crp.exact_power(n, round(d + p01, 6), p01) >= TARGET:
            return d
    return None


def power_at(n, delta, p01):
    return round(crp.exact_power(n, round(delta + p01, 6), p01), 4)


def evaluate(results=RES):
    results = Path(results)
    rp = json.loads((results / 'reliance-power/summary.json').read_text())
    rc = json.loads((results / 'reliance-cluster/summary.json').read_text())
    pilot = json.loads((results / 'reliance-family-kexaone-pilot/summary.json').read_text())
    fam = [json.loads(x) for x in (results / 'reliance-family/templates.jsonl').read_text().splitlines()
           if x.strip()]

    obs = rp['observed_estimable_summary']
    n_seeds = obs['n']                       # 24 estimable paired seeds
    k_cited = obs['cited_only']              # 5
    delta_obs = k_cited / n_seeds            # 0.2083
    seed_cluster = rc['pooled_units']['seed_level']['icc_deff_by_model']
    n_eff = seed_cluster['n_eff']            # 5.0
    expl = rc['pooled_units']['explanation_level']
    n_units = expl['n_units']                # 13
    models_est = rp['design']['models_estimable']
    models_non = rp['design']['models_non_estimable']
    min_p_n5 = rp['power']['min_attainable_two_sided_p_at_n5']

    # Design rows: (label, n pairs, effective n, note)
    designs = [
        ('Per model, five seeds (as run)', 5, 5.0, 'sealed prompt; greedy seeds'),
        ('Pooled estimable seeds', n_seeds, round(float(n_eff), 1), 'ICC 1.0, design effect 4.8'),
        ('Explanation units', n_units, float(n_units), 'distinct explanations; 1/13 cited-only'),
    ]
    # pilot estimability: templates whose full answer cites all table items
    cells = pilot['cells']
    n_pilot = len(cells)
    all_table = 0
    for t, c in cells.items():
        ids = c['full']['cited_ids']
        nt = sum(1 for i in ids if i.startswith('table-'))
        if nt == 4:
            all_table += 1
    n_templates = len(fam)
    est_if_rate = round(n_templates * (1 - all_table / n_pilot))
    rows = []
    for label, n, neff, note in designs:
        rows.append({
            'design': label, 'units': n, 'effective_n': neff,
            'mde80_p01_0': mde_for_n(n, 0.0), 'mde80_p01_10': mde_for_n(n, 0.10),
            'power_obs_p01_0': power_at(n, delta_obs, 0.0),
            'power_obs_p01_10': power_at(n, delta_obs, 0.10),
            'note': note,
        })
    rows.append({
        'design': '84-template reliance family', 'units': n_templates, 'effective_n': float(n_templates),
        'mde80_p01_0': mde_for_n(n_templates, 0.0), 'mde80_p01_10': mde_for_n(n_templates, 0.10),
        'power_obs_p01_0': power_at(n_templates, delta_obs, 0.0),
        'power_obs_p01_10': power_at(n_templates, delta_obs, 0.10),
        'note': '4 table + 4 graph + 40 retrieval items per template',
    })
    rows.append({
        'design': '  if 49/84 are table-estimable', 'units': est_if_rate, 'effective_n': float(est_if_rate),
        'mde80_p01_0': mde_for_n(est_if_rate, 0.0), 'mde80_p01_10': mde_for_n(est_if_rate, 0.10),
        'power_obs_p01_0': power_at(est_if_rate, delta_obs, 0.0),
        'power_obs_p01_10': power_at(est_if_rate, delta_obs, 0.10),
        'note': f'{all_table}/{n_pilot} pilot answers cite all four table items',
    })
    # the observed effect's required n
    n80_obs = {'p01_0': crp.min_n_for_power(delta_obs, 0.0),
               'p01_10': crp.min_n_for_power(delta_obs, 0.10)}
    grid = {f'{d:.2f}': {'p01_0': crp.min_n_for_power(d, 0.0), 'p01_10': crp.min_n_for_power(d, 0.10)}
            for d in EFFECT_GRID}
    return {
        'scope': 'committed reliance summaries and family records only; no new call, label or reading',
        'test': 'exact two-sided McNemar (binomial on discordant pairs), alpha=0.05, 80% power target',
        'observed': {
            'estimable_seeds': n_seeds, 'cited_only_seeds': k_cited,
            'cited_only_rate': round(delta_obs, 4),
            'explanation_units': n_units,
            'cited_only_units': expl['cited_only_units'],
            'cited_only_unit_rate': expl['rate'],
            'models_estimable': models_est, 'models_non_estimable': models_non,
            'seeds_non_estimable': rp['design']['seeds_non_estimable'],
            'seeds_total': rp['design']['seeds_total'],
            'min_attainable_two_sided_p_n5': min_p_n5,
            'power_at_n5_for_any_delta': 0.0,
            'icc': seed_cluster['icc'], 'design_effect': seed_cluster['deff'], 'n_eff': n_eff,
        },
        'designs': rows,
        'required_n_for_observed_effect': n80_obs,
        'required_n_grid': grid,
        'family': {
            'templates': n_templates, 'items_per_template': len(fam[0]['items']),
            'table_items': sum(1 for i in fam[0]['items'] if i['kind'] == 'table'),
            'graph_items': sum(1 for i in fam[0]['items'] if i['kind'] == 'graph'),
            'retrieval_items': sum(1 for i in fam[0]['items'] if i['kind'] == 'retrieval'),
            'citation_cap': 6,
            'pilot_templates': n_pilot,
            'pilot_answers_citing_all_table_items': all_table,
            'est_if_rate': est_if_rate,
        },
    }


def _fmt_mde(x):
    return 'unattainable' if x is None else f'{int(100 * x + 0.5):d}\\%'


def write_tex(res, path):
    L = [
        r'% generated from results/reliance-power, reliance-cluster and the reliance-family records by reliance_mde_audit.py',
        r'\begin{adjustbox}{max width=\textwidth}',
        r'{\scriptsize\setlength{\tabcolsep}{3pt}',
        r'\begin{tabular}{@{}>{\raggedright\arraybackslash}p{0.23\textwidth}rrrrr@{}}',
        r'\toprule',
        r'Design & Pairs & Eff.\ $n$ & MDE$_{80}$ (0\% / 10\% uncited) & Power at 20.8\% (0\% / 10\%) & Note \\',
        r'\midrule',
        r'\multicolumn{6}{@{}l}{\textit{(A) Realized kernel reliance design and the 84-template family}} \\',
    ]
    for r in res['designs']:
        L.append(f'{r["design"]} & {r["units"]} & {r["effective_n"]:g} & '
                 f'{_fmt_mde(r["mde80_p01_0"])} / {_fmt_mde(r["mde80_p01_10"])} & '
                 f'{round(100 * r["power_obs_p01_0"])}\\% / {round(100 * r["power_obs_p01_10"])}\\% & '
                 f'{r["note"]} \\\\')
    o = res['observed']
    n80 = res['required_n_for_observed_effect']
    obs_line = (f'Observed $5/{o["estimable_seeds"]}={100 * o["cited_only_rate"]:.1f}\\%$ seeds; '
                f'$1/{o["explanation_units"]}$ units & \\multicolumn{{5}}{{@{{}}l}}{{'
                f'80\\% power at the observed effect needs {n80["p01_0"]} pairs per model '
                f'(0\\% uncited; {n80["p01_10"]} at 10\\%); 5--30-point grid: '
                f'157/78/52/39/31/25 (0\\%), 817/249/129/84/60/46 (10\\%; Table~\\ref{{tab:reliance-power}})}} \\\\')
    n5_line = (f'At the run design $n=5$ & \\multicolumn{{5}}{{@{{}}l}}{{'
               f'the smallest attainable two-sided exact $p$ is ${o["min_attainable_two_sided_p_n5"]}$; '
               f'power is 0\\% for every $\\delta$; MDE$_{{80}}$ is unattainable}} \\\\')
    frozen = (f'Frozen kernel evidence (1 table, 1 graph item) & \\multicolumn{{5}}{{@{{}}l}}{{'
              f'non-estimable: {o["models_non_estimable"]}/10 models, '
              f'{o["seeds_non_estimable"]}/{o["seeds_total"]} seeds (all cite the sole table item; '
              f'Fisher $p=0.008$)}} \\\\')
    fam_line = (f'84-template family (4 table, 4 graph; cap 6) & \\multicolumn{{5}}{{@{{}}l}}{{'
                f'{res["family"]["pilot_answers_citing_all_table_items"]}/{res["family"]["pilot_templates"]} '
                f'pilot answers cite all four table items (no same-kind table control); if that rate held, '
                f'{res["family"]["est_if_rate"]}/{res["family"]["templates"]} templates would be table-estimable}} \\\\')
    L += [
        r'\midrule',
        r'\multicolumn{6}{@{}l}{\textit{(B) Observed effect and required sample (exact McNemar, two-sided $\alpha=0.05$)}} \\',
        obs_line,
        n5_line,
        r'\midrule',
        r'\multicolumn{6}{@{}l}{\textit{(C) Structural estimability}} \\',
        frozen,
        fam_line,
        r'\bottomrule',
        r'\end{tabular}',
        r'}',
        r'\end{adjustbox}',
    ]
    Path(path).write_text('\n'.join(L) + '\n')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--results', type=Path, default=RES)
    ap.add_argument('--out', type=Path, default=None)
    ap.add_argument('--tex', type=Path, default=None)
    a = ap.parse_args()
    res = evaluate(a.results)
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(res, indent=1) + '\n')
    if a.tex:
        write_tex(res, a.tex)
    for r in res['designs']:
        print(r['design'], r['units'], r['effective_n'], r['mde80_p01_0'], r['mde80_p01_10'],
              r['power_obs_p01_0'], r['power_obs_p01_10'])
    print('n80 observed', res['required_n_for_observed_effect'])
    print('family', res['family'])


if __name__ == '__main__':
    main()
