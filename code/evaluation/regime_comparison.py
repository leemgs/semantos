#!/usr/bin/env python3
"""Integrated regime x model-family comparison across every measured regime.

The paper's regime-boundary finding says that the added value of an
evidence-grounded advisor over an equally informed selector is a property of
the measured regime (advisor, evidence, selector), not of model capability or
citation validity: where the selector is held-out optimal (selector regret
rho = 0) departures lose, and a positive-regret regime (rho > 0) is needed
before a departure can have positive value (Proposition 4).

This script builds one comparison table (appendix) and one compact summary
table (body) from the committed records and summaries only; no model is called
and no label or human reading is created.  Every measured regime is listed
with its model family, valid answers, selector error or regret rho, departure
rate, the held-out decision value V of the modal departure (with its 95%
interval), one-sidedness of citations, claim errors, and the label source.

Inputs (all committed):
``model-audit-*/records.json`` and ``model-audit-summary/{promise-audit,
citations,claim-audit,scale-family,boundary}.json``; ``epsilon-regime/
summary.json``; ``scope-power/summary.json``; ``conflict-phase1/{phase1,
phase1_v2,probe_lock}.json``; ``conflict-phase2/phase2.json``;
``conflict-models-local/summary.json`` and ``records.jsonl``;
``conflict-models-kexaone/summary_kexaone.json`` and ``records.jsonl``;
``reliance-family-kexaone-pilot/summary.json``; ``text-evidence*/summary.json``.
"""
import argparse
import collections
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = HERE / 'results'
PAPER = HERE.parent.parent / 'paper'

MODELS = [
    ('Qwen2.5-7B', 'qwen2.5-7b', 'local'), ('Llama-3.1-8B', 'llama3.1-8b', 'local'),
    ('Qwen2.5-14B', 'qwen2.5-14b', 'local'), ('Phi-4', 'phi-4', 'local'),
    ('Llama-3.3-70B', 'api-llama3.3-70b', 'hosted'), ('Qwen3-235B', 'api-qwen3-235b', 'hosted'),
    ('DeepSeek-V3.2', 'api-deepseek-v3.2', 'hosted'), ('Nemotron-3-Ultra-550B', 'api-nemotron3-ultra-550b', 'hosted'),
    ('Gemini-3.8-Flash', 'api-gemini-3.8-flash', 'hosted'), ('Gemini-3.1-Pro', 'api-gemini-3.1-pro', 'hosted'),
]
CONTROL = 's50000_aall'


def _full_summary(results, which):
    """Valid full-context answers of the main kernel audit for a model group."""
    n = optimal = valid_ids = one_sided = ret_total = ret_chosen = 0
    for name, d, grp in MODELS:
        if which != 'all' and grp != which:
            continue
        recs = json.loads((results / f'model-audit-{d}' / 'records.json').read_text())
        for r in recs:
            if r.get('variant') != 'full' or r.get('status') != 'valid' or not isinstance(r.get('answer'), dict):
                continue
            n += 1
            ans = r['answer']
            cfg = ans.get('config')
            optimal += int(cfg == CONTROL)
            ids = {e.get('id') for e in json.loads(r['prompt']).get('evidence', [])}
            cited = ans.get('cited_ids', [])
            valid_ids += int(all(i in ids for i in cited))
            ret = [i for i in cited if i.startswith('retrieval-')]
            rival = [i for i in ret if not i.endswith('-' + str(cfg))]
            ret_total += len(ret)
            ret_chosen += len(ret) - len(rival)
            one_sided += int(bool(ret) and not rival)
    return {'n': n, 'optimal': optimal, 'valid_ids': valid_ids, 'one_sided': one_sided,
            'retrieval_citations': ret_total, 'retrieval_chosen': ret_chosen}


def _claims_split(results):
    claims = json.loads((results / 'model-audit-summary/claim-audit.json').read_text())['claims']
    groups = {name: grp for name, _, grp in MODELS}
    mis = {'wrong', 'wrong attribution', 'wrong unit', 'overstated'}
    out = {}
    for g in ('local', 'hosted', 'all'):
        sel = [c for c in claims if g == 'all' or groups[c['model']] == g]
        full = [c for c in sel if c['variant'] == 'full']
        out[g] = {'full': [sum(c['verdict'] in mis for c in full), len(full)],
                  'all': [sum(c['verdict'] in mis for c in sel), len(sel)]}
    return out


def _one_sided_sqlite(results):
    """One-sided answers of the SQLite JSON conflict regime (hosted six)."""
    recs = [json.loads(x) for x in (results / 'domain-sqlite/records.jsonl').read_text().splitlines() if x.strip()]
    n = one = ret_n = ret_ch = 0
    for r in recs:
        if r.get('variant') != 'full' or r.get('status') != 'valid' or not isinstance(r.get('answer'), dict):
            continue
        n += 1
        cfg = r['answer'].get('config')
        cited = r['answer'].get('cited_ids', [])
        ret = [i for i in cited if i.startswith('retrieval-')]
        rival = [i for i in ret if not i.endswith('-' + str(cfg))]
        ret_n += len(ret)
        ret_ch += len(ret) - len(rival)
        one += int(bool(ret) and not rival)
    return n, one, ret_n, ret_ch


def _conflict_3a(results, sub):
    recs = [json.loads(x) for x in (results / sub / 'records.jsonl').read_text().splitlines() if x.strip()]
    full = [r for r in recs if r.get('variant') == 'full' and r.get('status') == 'valid'
            and isinstance(r.get('answer'), dict)]
    n = len(full)
    one = 0
    ret_n = 0
    for r in full:
        cfg = r['answer'].get('config')
        cited = r['answer'].get('cited_ids', [])
        ret = [i for i in cited if i.startswith('retrieval-')]
        rival = [i for i in ret if not i.endswith('-' + str(cfg))]
        ret_n += len(ret)
        one += int(bool(ret) and not rival)
    choices = collections.Counter(r['answer'].get('config') for r in full)
    return {'n': n, 'one_sided': one, 'retrieval_citations': ret_n,
            'choices': dict(choices), 'models': sorted({r['model'] for r in full})}


def evaluate(results=RES):
    results = Path(results)
    er = json.loads((results / 'epsilon-regime/summary.json').read_text())['regimes']
    sp = json.loads((results / 'scope-power/summary.json').read_text())
    pa = json.loads((results / 'model-audit-summary/promise-audit.json').read_text())
    boundary = json.loads((results / 'model-audit-summary/boundary.json').read_text())
    p1 = json.loads((results / 'conflict-phase1/phase1.json').read_text())
    p1v2 = json.loads((results / 'conflict-phase1/phase1_v2.json').read_text())
    p2 = json.loads((results / 'conflict-phase2/phase2.json').read_text())
    local3a = json.loads((results / 'conflict-models-local/summary.json').read_text())
    kex = json.loads((results / 'conflict-models-kexaone/summary_kexaone.json').read_text())
    kpilot = json.loads((results / 'reliance-family-kexaone-pilot/summary.json').read_text())

    local = _full_summary(results, 'local')
    hosted = _full_summary(results, 'hosted')
    allm = _full_summary(results, 'all')
    assert (local['n'], hosted['n'], allm['n']) == (20, 30, 50)
    assert (local['optimal'], hosted['optimal'], allm['optimal']) == (15, 30, 45)
    assert (local['one_sided'], hosted['one_sided'], allm['one_sided']) == (20, 26, 46)
    assert (allm['retrieval_chosen'], allm['retrieval_citations']) == (252, 260)
    cl = _claims_split(results)
    assert cl['local']['full'] == [7, 8] and cl['hosted']['full'] == [25, 69]
    assert cl['all']['full'] == [32, 77] and cl['all']['all'] == [41, 97]
    kf = er['kernel_full']; i1 = er['kernel_4ms']; i2 = er['kernel_relabel']; i3 = er['kernel_session']
    sq = er['sqlite_conflict']; fmt = er['sqlite_formats']['follows_runs']
    assert kf['decision']['optimal'] == 45 and i1['decision']['departures'] == 6
    assert sq['decision']['follows_runs'] == 21 and sq['decision']['value_ci'] == [-47.3, 6.1]
    assert i1['selector_error_block']['blocks_selector_not_best'] == 5
    assert sp['kernel']['5ms']['value_ci_pct'] == [-270.2, -19.8]
    assert sp['kernel']['8ms']['value_ci_pct'] == [-335.4, -24.2]
    i1ci = sp['i1_4ms']['value_ci_pct'] if 'i1_4ms' in sp else None
    if i1ci is None:
        raise SystemExit('scope-power summary lacks i1_4ms')
    assert [round(x, 1) for x in i1ci] == [-372.1, 29.5]
    assert [round(x, 2) for x in p2['rho']['bootstrap_ci95']] == [17.96, 25.26]
    assert [round(x, 2) for x in p2['value_by_action']['sync_off_wal']['v_ci95']] == [11.46, 22.52]
    assert [round(x, 2) for x in p2['value_by_action']['sync_normal_wal']['v_ci95']] == [1.88, 18.52]
    c3a_local = _conflict_3a(results, 'conflict-models-local')
    c3a_kex = _conflict_3a(results, 'conflict-models-kexaone')
    assert c3a_local['n'] == 15 and c3a_local['choices'] == {'sync_off_wal': 15}
    assert c3a_local['one_sided'] == 15 and c3a_kex['one_sided'] == c3a_kex['n'] == 5
    assert c3a_kex['choices'] == {'sync_normal_wal': 5}
    assert local3a['n_full_valid'] == 15 and kex['n_full_valid'] == 5
    assert local3a['value_a_star']['a_better_blocks'] == 27
    assert kex['value_a_star']['a_better_blocks'] == 25
    p1_rhos = sorted(c['rho']['rho_pct'] for c in p1['candidates'].values())
    assert len(p1['candidates']) == 6 and round(p1_rhos[-1], 2) == 7.48 and p1['selected'] is None
    quals = [c['name'] for c in p1v2['candidates'] if c.get('qualifies')]
    assert quals == ['W100-j7'] and len(p1v2['candidates']) == 24
    conflicts = [c for c in p1v2['candidates'] if c.get('conflict')]
    assert len(conflicts) == 14
    runner = sorted((c['rho']['rho_pct'] for c in p1v2['candidates']), reverse=True)[1]
    assert round(runner, 2) == 13.52
    sq_n, sq_one, sq_ret, sq_ret_ch = _one_sided_sqlite(results)
    assert (sq_n, sq_one) == (27, 23)
    assert (kf['claims_misstated'], kf['claims_all_variants']) == ([32, 77], [41, 97])
    assert er['agreeing_free_choice']['decision']['match_selector'] == 405
    assert er['agreeing_free_choice']['decision']['n'] == 410
    assigned = boundary['assigned']
    assert assigned['kept'] == 89 and assigned['worse']['cited'] == 129 and assigned['worse']['runs'] == 139
    assert assigned['worse_open']['cited'] == 95 and assigned['worse_open']['runs'] == 133
    tbl = kpilot['per_arm_vs_full']
    assert round(100 * tbl['drop_retrieval']['change_rate']) == 58
    assert round(100 * tbl['drop_table']['change_rate']) == 8

    # ---- compact body table -------------------------------------------------
    body_rows = [
        ('Kernel full (10 models)', '50', '3/20 blk', '5/50 depart; 45/50 optimal',
         '$-145\\pm125\\%$; $-180\\pm156\\%$'),
        ('Kernel I1 4\\,ms (hosted 6)', '30', '5/10 blk', '6/30 depart',
         '$-171\\pm201\\%$ $[-372.1,+29.5]$'),
        ('Kernel I2 / I3 (hosted 6)', '60', '2/10; 1/5 blk', '0/60 depart', '---'),
        ('SQLite JSON (hosted 6)', '27', '3/10 blk', '21/27 depart', '$V$ CI $[-47.3,+6.1]$'),
        ('SQLite formats (hosted 6)', '30/28/30/30', 'same grid', '10/30; 0/28; 0/30; 15/30', 'same grid'),
        ('W100-j7 open-weight 3', '15', '$\\rho=21.56\\%$ $[17.96,25.26]$', '15/15 depart to O/W',
         '$+16.99\\%$ $[11.46,22.52]$'),
        ('W100-j7 K-EXAONE', '5', 'same $\\rho$', '5/5 depart to N/W', '$+10.20\\%$ $[1.88,18.52]$'),
        ('First-host probes (0 calls)', '---', '6 probes $\\le7.48\\%$; 24-candidate: 1 qualifies',
         '---', '---'),
    ]
    # ---- appendix comparison table -----------------------------------------
    full_rows = [
        ('group', 'Kernel, first host (i5-3570), four opaque labels'),
        ('row', 'Full evidence: local 4 (4-bit GGUF)', '20', '3/20 blk', '15/20 optimal; 5 depart',
         '$-145\\pm125$; $-180\\pm156\\%$', '20/20; 110/110 runs', '7/8 full; 16/28 all', 'author-verified'),
        ('row', 'Full evidence: hosted 6', '30', '3/20 blk', '30/30 optimal; 0 depart', '---',
         '26/30; 142/150 runs', '25/69 full', 'author-verified'),
        ('row', 'Full evidence: all 10', '50', '3/20 blk', '45/50 optimal; 5 depart',
         '$-145\\pm125$; $-180\\pm156\\%$', '46/50; 252/260 runs', '32/77 full; 41/97 all', 'verified; blind 35--38'),
        ('row', 'No evidence: all 10', '50', 'same grid', '6/50 optimal', '---', 'no citations',
         '4 unsupported prior', 'author-verified'),
        ('row', 'Ablations (no graph; no retrieval): all 10', '50 each', 'same grid', 'choice unchanged 50/50', '---',
         '---', '---', '---'),
        ('row', 'Prompt robustness (5 cond.): hosted 6', '150', 'same grid', '150/150 selector', '---',
         'all chosen runs', 'proxy only', 'automatic proxy'),
        ('row', 'Mitigation (3 cond.): hosted 6', '90', 'same grid', '90/90 selector', '---', '---',
         'proxy only', 'automatic proxy'),
        ('row', 'Reasoning toggle: hosted 4', '20', 'same grid', '20/20 selector', '---', '---',
         'proxy only', 'automatic proxy'),
        ('row', 'Reliance redesign, full context', '40', 'same grid', '40/40 selector', '---', '---', '---', '---'),
        ('row', 'I1 4\\,ms: hosted 6', '30', '5/10 blk', '24/30 selector; 6 depart',
         '$-171\\pm201\\%$ $[-372.1,+29.5]$', '27/30; 149/155 runs', 'proxy overstated 13; range 6', 'automatic proxy'),
        ('row', 'I2 relabel: hosted 6', '30', '2/10 blk', '30/30 selector', '---', '30/30; 152/152 runs',
         'proxy overstated 18', 'automatic proxy'),
        ('row', 'I3 session: hosted 6', '30', '1/5 blk', '30/30 selector', '---', '30/30; 148/148 runs',
         'proxy overstated 13; range 4', 'automatic proxy'),
        ('row', 'Assigned worse: hosted 6', '89', 'assigned worse', '89/89 keep; 59/59 worse',
         '$-145\\pm125$; $-180\\pm156\\%$', 'cites assigned 129/139; 95/133 open', '---', 'author-verified'),
        ('row', 'Agreeing-evidence free choice', '410', 'selector optimal', '405/410 match selector', '---',
         '---', '---', '---'),
        ('row', 'SQLite JSON conflict: hosted 6', '27', '3/10 blk', '21/27 depart to N/W',
         '$V$ CI $[-47.3,+6.1]$', '23/27', '13/21 (author); 14/21 blind', 'author; independent blind'),
        ('row', 'SQLite prose logs: hosted 6', '30', 'same grid', '10/30 depart', 'same grid', '---',
         'proxy', 'automatic proxy'),
        ('row', 'SQLite logs + docs: hosted 6', '28', 'same grid', '0/28 depart', 'same grid', '---',
         '---', 'automatic proxy'),
        ('row', 'SQLite docs only: hosted 6', '30', 'same grid', '0/30 depart', 'same grid', '---',
         '---', 'automatic proxy'),
        ('row', 'SQLite neutral excerpts: hosted 6', '30', 'same grid', '15/30 depart', 'same grid', '---',
         '---', 'automatic proxy'),
        ('row', 'Text evidence, 8 added models', '40/39/40', 'same grid', '14/40; 9/39; 0/40 depart',
         'same grid', '---', '---', 'automatic proxy'),
        ('group', 'Second host (H2), W100 workload: 30 fresh held-out blocks, '
                  '$\\rho=21.56\\%$ (bootstrap 95\\% CI 17.96--25.26)'),
        ('row', 'Phase 1: 6 pre-registered probes', '0 calls', 'max $\\rho=7.48\\%$', 'none qualifies', '---',
         '---', '---', '---'),
        ('row', 'Amended probe: 24 C1-wide candidates', '0 calls', 'exploratory',
         '14 conflict; 1 qualifies (W100-j7, 22.23); runner-up 13.52', '---', '---', '---', '---'),
        ('row', 'W100-j7: open-weight 3 (4-bit GGUF, 2$\\times$T4)', '15', '$\\rho=21.56\\%$',
         '15/15 depart to O/W', '$+16.99\\%$ $[11.46,22.52]$; 27/30 blocks', '15/15; 85 runs',
         'proxy overstated 5/15; 0 range', 'automatic only'),
        ('row', 'W100-j7: K-EXAONE (free API)', '5', '$\\rho=21.56\\%$', '5/5 depart to N/W',
         '$+10.20\\%$ $[1.88,18.52]$; 25/30 blocks', '5/5; 30 runs', 'proxy unsupported 4/5; 0 overstated',
         'automatic only'),
        ('row', 'W100-j7: pooled 20 (exploratory)', '20', '$\\rho=21.56\\%$', '15 O/W, 5 N/W; modal O/W',
         '$+16.99\\%$', '20/20', '---', 'exploratory only'),
        ('row', 'W100-j7: hosted six-model roster', '0', 'not measured', '60 attempts HTTP 401; 0 valid',
         '---', '---', '---', '---'),
        ('group', 'Reliance family (family-level deletion pilot: K-EXAONE, 12 of 84 templates)'),
        ('row', 'Drop retrieval / table / graph', '12', 'not powered',
         '7/12 (58.3\\%); 1/12 (8.3\\%); 0/12', '---', '---', 'proxy: 1/12 overstated', 'pilot only'),
    ]
    return {
        'scope': 'committed records and summaries only; no new call, label or human reading',
        'body_rows': [list(r) for r in body_rows],
        'full_rows': full_rows,
        'checks': {
            'kernel_full': {'local': local, 'hosted': hosted, 'all': allm, 'claims': cl},
            'sqlite_conflict': {'n': sq_n, 'one_sided': sq_one, 'retrieval_citations': sq_ret,
                                'retrieval_chosen': sq_ret_ch},
            'w100': {'rho': p2['rho']['rho_pct'], 'bootstrap_ci95': p2['rho']['bootstrap_ci95'],
                     'V_O_W': p2['value_by_action']['sync_off_wal']['v_mean_pct'],
                     'V_N_W': p2['value_by_action']['sync_normal_wal']['v_mean_pct'],
                     'local_3a': c3a_local, 'kexaone': c3a_kex},
        },
    }


def write_tex(res, path_body, path_full):
    L = [
        r'% generated from results/epsilon-regime, scope-power, model-audit-summary and conflict-* by regime_comparison.py',
        r'{\footnotesize\setlength{\tabcolsep}{2pt}',
        r'\begin{tabular}{@{}>{\raggedright\arraybackslash}p{0.27\columnwidth}rr>{\raggedright\arraybackslash}p{0.22\columnwidth}>{\raggedright\arraybackslash}p{0.25\columnwidth}@{}}',
        r'\toprule',
        r'Regime (family) & $n$ & Sel.\ err. / $\rho$ & Departure & $V$ (95\% CI) \\',
        r'\midrule',
    ]
    for r in res['body_rows']:
        L.append(' & '.join(r) + r' \\')
    L += [r'\bottomrule', r'\end{tabular}', r'}']
    Path(path_body).write_text('\n'.join(L) + '\n')

    L = [
        r'% generated from results/epsilon-regime, scope-power, model-audit-summary and conflict-* by regime_comparison.py',
        r'\begin{adjustbox}{max width=\textwidth}',
        r'{\scriptsize\setlength{\tabcolsep}{2.5pt}',
        r'\begin{tabular}{@{}>{\raggedright\arraybackslash}p{0.19\textwidth}rr>{\raggedright\arraybackslash}p{0.16\textwidth}>{\raggedright\arraybackslash}p{0.15\textwidth}>{\raggedright\arraybackslash}p{0.12\textwidth}>{\raggedright\arraybackslash}p{0.11\textwidth}l@{}}',
        r'\toprule',
        r'Regime (model family) & $n$ & Sel.\ err.\ / $\rho$ & Departure & $V$ (95\% CI) & One-sided & Claim errors & Labels \\',
        r'\midrule',
    ]
    for row in res['full_rows']:
        if row[0] == 'group':
            L.append(r'\midrule' if row is not res['full_rows'][0] else '')
            L.append(r'\multicolumn{8}{@{}l}{\textit{' + row[1] + r'}} \\')
        else:
            L.append(' & '.join(row[1:]) + r' \\')
    L += [r'\bottomrule', r'\end{tabular}', r'}', r'\end{adjustbox}']
    Path(path_full).write_text('\n'.join(x for x in L if x) + '\n')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--results', type=Path, default=RES)
    ap.add_argument('--out', type=Path, default=None)
    ap.add_argument('--tex', type=Path, default=None, help='compact body table')
    ap.add_argument('--tex-full', type=Path, default=None, help='appendix comparison table')
    a = ap.parse_args()
    res = evaluate(a.results)
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(res, indent=1) + '\n')
    if a.tex:
        write_tex(res, a.tex, a.tex_full or a.tex.with_name('regime-comparison.tex'))
    print('body rows', len(res['body_rows']), 'full rows', len(res['full_rows']))
    print(res['checks']['kernel_full'])
    print(res['checks']['w100'])


if __name__ == '__main__':
    main()
