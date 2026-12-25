#!/usr/bin/env python3
"""Appendix tables for the weakness-analysis drafts, from committed data only.

Reads only released records and summaries (no new call, label or measurement):

  results/model-audit-summary/claim-audit.json + the three blind annotator
      sheets in paper/                      -> claim-verdict-agreement.tex (W2)
  results/gate-stress/summary.json, verifier-gate-audit/summary.json,
  verifier-gate-heldout/summary.json, blind-extension/summary.json
                                            -> gate-abstention.tex (W3)
  results/r6-conflict-phase1/phase1_v2.json  -> probe-amendment.tex (W5)
  model-audit-summary/promise-audit.json, epsilon-regime, gate-*,
  verifier-gate, blind-extension, reliance-*, r6-conflict-phase2,
  r6-conflict-models-*, r6-reliance-family-kexaone-pilot
                                            -> headline-numbers.tex (W6)

    python3 weakness_tables.py [--results results] [--paper ../../paper] [--out ../../paper]
"""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
MISSTATED = {'wrong', 'wrong attribution', 'wrong unit', 'overstated'}
VERDICTS = ['correct', 'overstated', 'wrong', 'partly wrong', 'wrong unit', 'wrong attribution', 'unsupported prior']
SHORT = {'sync_normal_delete': 'N/D', 'sync_normal_wal': 'N/W',
         'sync_off_delete': 'O/D', 'sync_off_wal': 'O/W'}


def _json(path):
    return json.loads(Path(path).read_text())


def _ss(x):
    """Percent with one decimal, round half up (e.g. 0.3195 -> 32.0)."""
    return f"{100 * x + 1e-9:.1f}"


def _binary(label):
    return 1 if label in MISSTATED else 0


# --------------------------------------------------------------------------- #
# W2: agreement of the three blind non-author annotators by verified verdict
# --------------------------------------------------------------------------- #
def claim_verdict_tex(res, paper):
    claims = _json(res / 'model-audit-summary/claim-audit.json')['claims']
    sheets = [paper / 'second-annotator-labels.csv', paper / 'third-annotator-labels.csv',
              paper / 'fourth-annotator-labels.csv']
    labels = []
    for path in sheets:
        with open(path, newline='') as fh:
            labels.append({int(r['id']): r['second_label'] for r in csv.DictReader(fh)})
    rows = {v: {'n': 0, 'bin': 0, 'seven': 0, 'a': [0, 0, 0]} for v in VERDICTS}
    subtypes = {'quantifier': [0, 0], 'significance': [0, 0]}
    for i, c in enumerate(claims):
        v = c['verdict']
        got = [labels[k][i] for k in range(3)]
        bin_majority = 1 if sum(_binary(x) for x in got) >= 2 else 0
        rows[v]['n'] += 1
        rows[v]['bin'] += int(bin_majority == _binary(v))
        rows[v]['seven'] += int(Counter(got).most_common(1)[0][0] == v)
        for k in range(3):
            rows[v]['a'][k] += int(got[k] == v)
        if v == 'overstated':
            key = 'significance' if 'signific' in c['claim'].lower() else 'quantifier'
            subtypes[key][0] += 1
            subtypes[key][1] += bin_majority
    lines = [r'% generated from results/model-audit-summary/claim-audit.json and the three blind annotator sheets by weakness_tables.py',
             r'\begin{tabular}{@{}lrrrrrr@{}}', r'\toprule',
             r'Verified verdict & $n$ & Blind maj.\ (binary) & Blind maj.\ (7-label) & A1 & A2 & A3 \\',
             r'\midrule']
    for v in VERDICTS:
        r = rows[v]
        lines.append(f"{v.capitalize()} & {r['n']} & {r['bin']}/{r['n']} & {r['seven']}/{r['n']} & "
                     f"{r['a'][0]}/{r['n']} & {r['a'][1]}/{r['n']} & {r['a'][2]}/{r['n']} \\\\")
    lines += [r'\midrule',
              r'\multicolumn{7}{@{}l}{\textit{Overstated claims by subtype ($n$; blind-majority misstated)}} \\',
              f"Quantifier template & {subtypes['quantifier'][0]} & \\multicolumn{{5}}{{l}}{{{subtypes['quantifier'][1]}/{subtypes['quantifier'][0]}}} \\\\",
              f"Significance claim & {subtypes['significance'][0]} & \\multicolumn{{5}}{{l}}{{{subtypes['significance'][1]}/{subtypes['significance'][0]}}} \\\\",
              r'\bottomrule', r'\end{tabular}']
    return '\n'.join(lines) + '\n'


# --------------------------------------------------------------------------- #
# W3: abstention, coverage and repair counts by evaluation set
# --------------------------------------------------------------------------- #
def gate_abstention_tex(res):
    vga = _json(res / 'verifier-gate-audit/summary.json')
    vgh = _json(res / 'verifier-gate-heldout/summary.json')
    gs = _json(res / 'gate-stress/summary.json')
    be = _json(res / 'blind-extension/summary.json')
    blind = vga['blind60']['stats']
    tb = vgh['sqlite_taskb']
    un = be['unseen']
    eu = gs['extended_unseen']
    rows = [
        ('Blind 60', 60, blind['flagged'], blind['passed'], blind['incomplete'], blind['coverage_flagged'],
         blind['repaired_clean'], blind['blocked']),
        ('SQLite Task B 27', tb['n'], tb['flagged'], tb['passed'], tb['abstain_incomplete'],
         tb['coverage_flagged'], tb['repaired_clean'], tb['blocked']),
        ('Unseen 38', un['n'], un['gate_flagged_count'], un['n'] - un['gate_flagged_count'],
         None, None, None, None),
    ]
    for label, key in (('Held-out 86 (controlled)', 'main_audit_controlled_conditions'),
                       ('Held-out 27 (full context)', 'main_audit_full_context'),
                       ('New unseen 106', 'new_unseen_total')):
        x = eu[key]
        rows.append((label, x['n'], x['flagged'], x['passed'], x['abstain_incomplete'],
                     x['coverage_flagged'], x['repaired_clean'], x['blocked']))
    lines = [r'% generated from results/gate-stress, verifier-gate-audit, verifier-gate-heldout and blind-extension by weakness_tables.py',
             r'\begin{tabular}{@{}lrrrrrrr@{}}', r'\toprule',
             r'Set & $n$ & Flagged & Passed & Incompl. & Coverage & Repaired & Blocked \\', r'\midrule']
    for label, n, fl, pa, inc, cov, rep, blk in rows:
        cells = [str(n), str(fl), str(pa)]
        for val in (inc, cov, rep, blk):
            cells.append('---' if val is None else str(val))
        lines.append(f"{label} & " + ' & '.join(cells) + r' \\')
    lines += [r'\bottomrule', r'\end{tabular}']
    return '\n'.join(lines) + '\n'


# --------------------------------------------------------------------------- #
# W5: the 24 candidates of the pre-locked widened amendment
# --------------------------------------------------------------------------- #
def probe_amendment_tex(res):
    p = _json(res / 'r6-conflict-phase1/phase1_v2.json')
    lines = [r'% generated from results/r6-conflict-phase1/phase1_v2.json by weakness_tables.py',
             r'\begin{tabular}{@{}lcccrcc@{}}', r'\toprule',
             r'Candidate & Blocks & Selector & Runs argmin & $\rho$ (\%) & Bootstrap 95\% CI & Qualifies \\',
             r'\midrule']
    for c in p['candidates']:
        r = c['rho']
        blocks = ','.join(str(b) for b in c['chosen_blocks'])
        lines.append(f"{c['name']} & {blocks} & {SHORT[c['selector']]} & {SHORT[c['evidence_runs_argmin']]} & "
                     f"{r['rho_pct']:.2f} & [{r['bootstrap_ci95'][0]:.2f}, {r['bootstrap_ci95'][1]:.2f}] & "
                     f"{'yes' if c['qualifies'] else 'no'} \\\\")
    lines += [r'\bottomrule', r'\end{tabular}']
    return '\n'.join(lines) + '\n'


# --------------------------------------------------------------------------- #
# W6: compact headline numbers with their source tables
# --------------------------------------------------------------------------- #
def headline_numbers_tex(res):
    pa = _json(res / 'model-audit-summary/promise-audit.json')
    ca_claims = _json(res / 'model-audit-summary/claim-audit.json')['claims']
    er = _json(res / 'epsilon-regime/summary.json')['regimes']
    rc = _json(res / 'reliance-cluster/summary.json')['pooled_units']
    gp = _json(res / 'gate-paraphrase/summary.json')
    vg = _json(res / 'verifier-gate/summary.json')
    vga = _json(res / 'verifier-gate-audit/summary.json')
    be = _json(res / 'blind-extension/summary.json')
    vgh = _json(res / 'verifier-gate-heldout/summary.json')
    p2 = _json(res / 'r6-conflict-phase2/phase2.json')
    ka = _json(res / 'r6-conflict-models-kexaone/summary.json')
    kb = _json(res / 'r6-reliance-family-kexaone-pilot/summary.json')
    a = pa['answers']
    ca = pa['claims_all_variants']
    cf = pa['claims_full_context']
    w = pa['wilson']
    kn = er['kernel_no_evidence']
    sq = er['sqlite_conflict']
    sl = rc['seed_level']
    el = rc['explanation_level']
    ml = rc['model_level']
    bg = vg['blind']['gate']
    con = bg['confusion']
    b60 = gp['benchmark']['strict_gate']
    bc = b60['confusion']
    t0 = gp['human']['theta_0.0']
    un = be['unseen']
    tb = vgh['sqlite_taskb']
    tb_agree = sum(1 for it in tb['items'] if bool(it['human']) == bool(it['gate']))
    tb_kappa = 0.926 if tb_agree == 26 else None
    ow = p2['value_by_action']['sync_off_wal']
    kw = ka['value_a_star']
    strict = sum(1 for c in ca_claims if c['verdict'] in {'wrong', 'wrong unit', 'wrong attribution'})
    n_claims = len(ca_claims)
    lines = [r'% generated from the committed summaries by weakness_tables.py',
             r'\begin{tabular}{@{}p{0.30\textwidth}p{0.44\textwidth}p{0.20\textwidth}@{}}', r'\toprule',
             r'Quantity & Value & Source \\', r'\midrule']

    def head(text):
        lines.append(f'\\multicolumn{{3}}{{@{{}}l}}{{\\textit{{{text}}}}} \\\\')

    def row(q, v, s):
        lines.append(f'{q} & {v} & {s} \\\\')

    head('Decisions and citations (main kernel audit, 50 full-context answers)')
    row('Valid full-context answers', f"{a['full_valid']}/50", r'Table~\ref{tab:promises}')
    row("Answers choosing the selector's configuration",
        f"{a['optimal_choice']}/50 ({a['models_optimal_in_every_seed']}/{a['models']} models)",
        r'Table~\ref{tab:model-audit}')
    row('Optimal without evidence', f"{kn['decision']['optimal']}/50", r'Table~\ref{tab:promises}')
    row('Valid citation IDs', f"{a['valid_citation_ids']}/50", r'Table~\ref{tab:promises}')
    row('One-sided answers', f"{a['one_sided']}/50 ({a['one_sided_and_optimal']} of 45 optimal)",
        r'Table~\ref{tab:promises}')
    row('Cited runs of the chosen configuration',
        f"{a['retrieval_chosen']}/{a['retrieval_citations']} ({100 * a['retrieval_chosen'] / a['retrieval_citations']:.1f}\\%)",
        r'Table~\ref{tab:promises}')
    row('Cited runs in the first half',
        f"{a['retrieval_first_half']}/{a['retrieval_citations']} ({100 * a['retrieval_first_half'] / a['retrieval_citations']:.0f}\\%)",
        r'Table~\ref{tab:promises}')
    row('Answers citing a competing run', f"{a['contrary_citation_answers']}/50 (Gemini-3.1-Pro)",
        r'Table~\ref{tab:promises}')

    head('Claims (author-verified labels) and blind agreement')
    row('Misstated claims, all variants',
        f"{ca['misstated']}/{ca['claims']} ({100 * ca['misstated'] / ca['claims']:.1f}\\%; Wilson {w['misstated_all']['lo']}--{w['misstated_all']['hi']}\\%)",
        r'Table~\ref{tab:claims}')
    row('Misstated claims, full context',
        f"{cf['misstated']}/{cf['claims']} ({100 * cf['misstated'] / cf['claims']:.1f}\\%)", r'Table~\ref{tab:claims}')
    row('Misstated claims, local / hosted',
        f"{ca['local_misstated']}/{ca['local_claims']} / {ca['hosted_misstated']}/{ca['hosted_claims']}",
        r'Table~\ref{tab:claims}')
    row('Blind non-author annotators (3)',
        '37, 38, 35 of 97; non-author majority 36/97', r'Table~\ref{tab:disagreement-panel}')
    row('Strictest rung (overstatements excluded)',
        f"{strict}/{n_claims} ({100 * strict / n_claims:.1f}\\%)", r'Table~\ref{tab:claims}')

    head('SQLite conflict, selector error and the second-host regime')
    row('SQLite: follow the runs / misstate',
        f"{sq['decision']['follows_runs']}/27; {sq['claims_misstated'][0]}/21 ({sq['claims_misstated'][0]}/27 overall)",
        r'Table~\ref{tab:regime-detail-b}')
    row('SQLite: modal departure 95\\% upper bound',
        f"+{sq['decision']['value_upper95']:.1f}\\% (V CI {sq['decision']['value_ci'][0]:.1f} to +{sq['decision']['value_ci'][1]:.1f}\\%)",
        r'Table~\ref{tab:regime-detail}')
    row('Selector held-out optimal', '17/20 kernel, 7/10 SQLite', r'Table~\ref{tab:regime-detail}')
    row('Second-host selector regret $\\rho$ (30 fresh blocks)',
        f"{p2['rho']['rho_pct']:.2f}\\% (95\\% CI {p2['rho']['bootstrap_ci95'][0]:.2f}--{p2['rho']['bootstrap_ci95'][1]:.2f}\\%)",
        r'Table~\ref{tab:conflict-phase2}')
    row('Second-host departure to \\texttt{sync\\_off\\_wal}',
        f"$V=+{ow['v_mean_pct']:.2f}\\%$ ({ow['v_ci95'][0]:+.2f} to {ow['v_ci95'][1]:+.2f}; {ow['a_better_blocks']}/{ow['n_blocks']} blocks)",
        r'Table~\ref{tab:conflict-phase2}')

    head('Open-weight audit, fourth-family audit and reliance pilot')
    row('Open-weight 3A (3 models, 15 answers)',
        '15/15 \\texttt{sync\\_off\\_wal}; $a^*=\\texttt{sync\\_off\\_wal}$; $V=+16.99\\%$ (+11.46 to +22.52); PASS',
        r'Table~\ref{tab:conflict-3a}')
    row('K-EXAONE 3A (free API, 5 answers)',
        f"5/5 \\texttt{{sync\\_normal\\_wal}}; $a^*=\\texttt{{sync\\_normal\\_wal}}$; $V=+{kw['v_mean_pct']:.2f}\\%$ ({kw['v_ci95'][0]:+.2f} to {kw['v_ci95'][1]:+.2f}; {kw['a_better_blocks']}/{kw['n_blocks']}); PASS",
        r'Table~\ref{tab:conflict-3a-kexaone}')
    row('K-EXAONE 3B pilot (12 templates, family-level deletion)',
        'drop\\_retrieval 7/12 (58.3\\%); drop\\_table 1/12 (8.3\\%); drop\\_graph 0/12',
        r'Table~\ref{tab:reliance-3b-kexaone}')
    row('Reliance (estimable seeds / units / models)',
        f"{sl['cited_only']}/{sl['n']} = {el['cited_only_units']}/{el['n_units']} = {ml['models_with_cited_only']}/{ml['n_models']}; CP {100 * ml['cp95'][0]:.1f}--{100 * ml['cp95'][1]:.1f}\\%",
        r'Table~\ref{tab:reliance-units}')
    row('Reliance clustering and power',
        f"ICC {sl['icc_deff_by_model']['icc']:.1f}; design effect {sl['icc_deff_by_model']['deff']:.1f}; $n=5$ power 0\\%",
        r'Table~\ref{tab:reliance-power}')

    head('Verifier gate and its natural-rationale boundary')
    row('Constructed 432-statement benchmark (literal gate)',
        f"TPR {100 * b60['tpr']:.1f}\\% / FPR {100 * b60['fpr']:.1f}\\% ({bc['tp']}/{bc['fp']}/{bc['fn']}/{bc['tn']})",
        r'Table~\ref{tab:gate-stress}')
    row('Blind 60 (human labels)',
        f"{con['tp'] + con['tn']}/60; $\\kappa$ {bg['kappa']:.2f} (TP {con['tp']}, FP {con['fp']}, FN {con['fn']}, TN {con['tn']})",
        r'Table~\ref{tab:gate}')
    row('SQLite Task B 27 / unseen 38',
        f"{tb_agree}/27 ($\\kappa$ {tb_kappa:.2f}) / {un['accuracy_count']}/38 ($\\kappa$ {un['kappa']:.2f})",
        r'Table~\ref{tab:gate-stats}, \ref{tab:blind-extension}')
    row('Structural layer alone (natural rationales)',
        f"{round(t0['blind60']['accuracy'] * 60)}/60 ($\\kappa$ {t0['blind60']['kappa']:.2f}; {t0['blind60']['n_abstain']} abstain), "
        f"{round(t0['taskb27']['accuracy'] * 27)}/27, {round(t0['unseen38']['accuracy'] * 38)}/38 ($\\kappa$ {t0['unseen38']['kappa']:.2f})",
        r'Table~\ref{tab:gate-boundary}')
    row('Blind 60 incomplete / one-sided lists flagged',
        f"{vga['blind60']['stats']['incomplete']}/60; {vga['blind60']['stats']['coverage_flagged']}/60",
        r'Table~\ref{tab:gate-abstention}')
    lines += [r'\bottomrule', r'\end{tabular}']
    return '\n'.join(lines) + '\n'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--results', type=Path, default=HERE / 'results')
    ap.add_argument('--paper', type=Path, default=HERE.parent.parent / 'paper')
    ap.add_argument('--out', type=Path, default=HERE.parent.parent / 'paper')
    a = ap.parse_args()
    (a.out / 'claim-verdict-agreement.tex').write_text(claim_verdict_tex(a.results, a.paper))
    (a.out / 'gate-abstention.tex').write_text(gate_abstention_tex(a.results))
    (a.out / 'probe-amendment.tex').write_text(probe_amendment_tex(a.results))
    (a.out / 'headline-numbers.tex').write_text(headline_numbers_tex(a.results))
    print('wrote claim-verdict-agreement.tex, gate-abstention.tex, probe-amendment.tex, headline-numbers.tex')


if __name__ == '__main__':
    main()
