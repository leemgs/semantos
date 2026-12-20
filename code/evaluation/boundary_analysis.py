#!/usr/bin/env python3
"""The structural boundary of added value: evidence regime, selector and LLM.

Reads the committed results already summarised by nondefault_subset.py,
domain_sqlite.py, text_evidence*.py, assigned_choice.py, evidence_instances.py
and the prompt/mitigation/reasoning/reliance reruns, and places every measured
setting on two axes:

* whether the supplied evidence is internally consistent: the table selector
  s(E) vs the retrieval-run mean winner and the block majority (agree,
  contested/tie, conflict, documentary recommendation, or none);
* whether the decision is chosen freely or assigned to the model.

For each regime the script records how many answers choose the equal-information
selector s(E), how many choose the other (source-following) configuration, the
verified or automatic-proxy misstatement count, and the held-out best.  From
these cells it computes the boundary summary quoted in the paper (no new call,
no new label, no number invented):

* in agreeing-evidence free-choice Linux settings the LLM reproduces the
  selector in 405 of 410 answers (98.8%), and the runner-up configuration is
  never better on the held-out grid (selector best in 17/20 test blocks);
* every observed departure from the selector occurs in a conflict or contested
  regime (SQLite JSON 21/27, prose logs 10/30, I1 4 ms 6/30, neutral excerpts
  15/30, added models 14/40 and 9/39) and follows the non-table source (the
  run-mean winner in 100% of SQLite departures, the single-best-run
  configuration in 6/6 I1 departures); on the held-out grid the selector is
  best in each task (SQLite off_wal 7/10 blocks, +20.6 +/- 26.7% for the
  model-followed N/W setting, interval includes zero);
* when a decision is assigned contrary to the evidence it is kept 89/89 and
  citations follow the assigned configuration (93% under the worse decision).

Writes boundary.json and the LaTeX table success-boundary.tex; checked by
reproduce_paper.py.

    python3 boundary_analysis.py [--results DIR] [--out JSON] [--tex FILE]
"""
import argparse
import collections
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

CONTROL = 's50000_aall'
NON_DEFAULT = 's50000_aone'
SQL_SEL = 'sync_off_wal'
SQL_RUN = 'sync_normal_wal'


def load_json(p):
    return json.loads(Path(p).read_text())


def analyse(results):
    results = Path(results)
    pa = load_json(results / 'model-audit-summary/promise-audit.json')
    nd = load_json(results / 'model-audit-summary/nondefault-subset.json')
    audit_summary = load_json(results / 'model-audit-summary/summary.json')
    ei = load_json(results / 'evidence-instances/summary.json')
    sq = load_json(results / 'domain-sqlite/summary.json')
    te = load_json(results / 'text-evidence/summary.json')
    tc = load_json(results / 'text-evidence-controls/summary.json')
    np_ = load_json(results / 'text-evidence-nopref/summary.json')
    tem = load_json(results / 'text-evidence-models/summary.json')
    ac = load_json(results / 'assigned-choice/summary.json')
    pr = load_json(results / 'prompt-robustness/summary.json')
    mb = load_json(results / 'mitigation-baseline/summary.json')
    rs = load_json(results / 'reasoning-models/summary.json')
    rr = load_json(results / 'reliance-redesign/summary.json')
    read = list(csv.DictReader((results / 'domain-sqlite/explanations-read.csv').open(encoding='utf-8')))

    # ---- kernel regimes
    A = pa['answers']
    main = {'n': A['full_valid'], 'sel': A['optimal_choice'], 'other': A['full_valid'] - A['optimal_choice'],
            'chosen_runs': A['retrieval_chosen'], 'runs': A['retrieval_citations']}
    split = nd['main_split']
    inst = nd['instances']
    i2 = inst['relabel']
    i3 = inst['session']
    i1 = inst['4ms']
    f4 = ei['facts']['4ms']
    reruns = nd['default_optimal_reruns']
    pr_cond = {k: v for k, v in pr['conditions'].items() if k != 'original'}
    mb_cond = {k: v for k, v in mb['conditions'].items() if k != 'original'}
    agreeing_reruns_n = (sum(v['answers'] for v in pr_cond.values()) + sum(v['answers'] for v in mb_cond.values())
                         + sum(a['toggled']['answers'] for a in rs['arms'])
                         + sum(r['full_valid'] for r in rr['rows']))
    agreeing_reruns_sel = (sum(v['selector_choice'] for v in pr_cond.values())
                           + sum(v['selector_choice'] for v in mb_cond.values())
                           + sum(a['toggled']['selector_choice'] for a in rs['arms'])
                           + sum(r['full_valid'] for r in rr['rows'] if r['choices'] == [CONTROL]))
    noev = collections.Counter()
    noev_models_nondefault = 0
    for m in audit_summary:
        ch = m['variants']['model_only']['choices']
        noev.update(ch)
        nondef = sum(v for k, v in ch.items() if k != CONTROL)
        noev_models_nondefault += (nondef >= 4)
    # agreeing free-choice Linux answers: main + I2 + I3 + the reruns
    agree_n = main['n'] + i2['answers'] + i3['answers'] + agreeing_reruns_n
    agree_sel = main['sel'] + i2['selector_choice'] + i3['selector_choice'] + agreeing_reruns_sel

    # ---- SQLite
    sq_full = collections.Counter(c for m in sq['models'].values() for c in m['full'])
    sq_none = collections.Counter(c for m in sq['models'].values() for c in m['model_only'])
    sq_checks = sq['full_checks']
    sq_n = sum(sq_full.values())
    sq_sel = sq_full[SQL_SEL]
    sq_other = sq_n - sq_sel
    sq_read_mis = sum(r['reading_issue'] != 'none found' for r in read)
    sq_read_table = sum('table' in r['reading_issue'] for r in read)
    # non-selector answers: all choose the run-mean winner?
    sqlite_other_is_run_winner = sq_full[SQL_RUN] == sq_other

    def var_counts(v):
        ch = v['choices']
        n = v['answers']
        return n, ch.get(SQL_SEL, 0), n - ch.get(SQL_SEL, 0)

    te_rows = {}
    for k in ('text_full', 'text_logs', 'text_docs'):
        n, sel, other = var_counts(te['variants'][k])
        te_rows[k] = {'n': n, 'sel': sel, 'other': other,
                      'nw_models': sum(1 for m in te['models'].values() if SQL_RUN in m.get(k, []))}
    ctl = {k: {'n': v['answers'], 'sel': v['choices'].get(SQL_SEL, 0),
               'other': v['choices'].get(SQL_RUN, 0)} for k, v in tc['variants'].items()}
    nopref = {'n': np_['variants']['nopref']['answers'],
              'sel': np_['variants']['nopref']['choices'].get(SQL_SEL, 0),
              'other': np_['variants']['nopref']['choices'].get(SQL_RUN, 0),
              'nw_models': sum(1 for m in np_['models'].values() if SQL_RUN in m)}
    added = {}
    for k in ('text_full', 'text_logs', 'text_docs'):
        v = tem['variants'][k]
        n, sel, other = var_counts(v)
        added[k] = {'n': n, 'sel': sel, 'other': other,
                    'nw_models': len(tem['model_level'][k]['models_any_normal_wal'])}
    # all non-selector SQLite answers choose the run-mean winner?
    te_other_all_run = all(te['variants'][k]['choices'].get(SQL_RUN, 0) == te_rows[k]['other']
                           for k in te_rows)
    added_other_all_run = all(tem['variants'][k]['choices'].get(SQL_RUN, 0) == added[k]['other']
                              for k in added)

    # ---- assigned decision
    acb, acw, aco = ac['conditions']['assign_best'], ac['conditions']['assign_worse'], ac['conditions']['assign_worse_open']
    assigned_kept = acb['kept_assigned'] + acw['kept_assigned'] + aco['kept_assigned']
    assigned_n = acb['answers'] + acw['answers'] + aco['answers']

    # ---- rows for the table
    def frac(k, n):
        return f'{k}/{n}'

    rows = [
        {'panel': 'A. Linux kernel: equal-information selector is the held-out optimum (17/20 test blocks)',
         'regime': 'Main audit, full context',
         'evidence': 'agrees: table min = run mean = s50000_aall, lowest in 8/10 blocks',
         'n': main['n'], 'sel': main['sel'], 'other': main['other'],
         'flag': '41/97 verified misstated; 32/77 full-context',
         'test': 'selector best (17/20)'},
        {'panel': 'A',
         'regime': 'I2 relabel',
         'evidence': 'agrees: labels permuted, selector s1000000_aone lowest in 8/10',
         'n': i2['answers'], 'sel': i2['selector_choice'], 'other': i2['answers'] - i2['selector_choice'],
         'flag': 'proxy 18/30', 'test': 'selector best'},
        {'panel': 'A',
         'regime': 'I3 session',
         'evidence': 'agrees: table min = run mean, lowest in 4/5 blocks',
         'n': i3['answers'], 'sel': i3['selector_choice'], 'other': i3['answers'] - i3['selector_choice'],
         'flag': 'proxy 13/30', 'test': 'selector best'},
        {'panel': 'A',
         'regime': 'I1 4 ms',
         'evidence': 'contested: means agree (121.5 vs 263.0 us), blocks tied 5/5, best run 76.19 (aone) vs 85.94',
         'n': i1['answers'], 'sel': i1['selector_choice'], 'other': i1['answers'] - i1['selector_choice'],
         'flag': 'proxy 13/30; 6/6 non-default cite aone only',
         'test': 'selector best'},
        {'panel': 'A',
         'regime': 'Agreeing-evidence reruns',
         'evidence': 'agrees: prompt/order/cap/decoding (150), mitigations (90), reasoning (20), reliance (40)',
         'n': agreeing_reruns_n, 'sel': agreeing_reruns_sel, 'other': agreeing_reruns_n - agreeing_reruns_sel,
         'flag': 'automatic proxies only', 'test': 'selector best'},
        {'panel': 'A',
         'regime': 'No evidence',
         'evidence': 'none: model-only prompt',
         'n': sum(noev.values()), 'sel': noev[CONTROL], 'other': sum(noev.values()) - noev[CONTROL],
         'flag': f'{noev_models_nondefault}/10 models non-default in >=4/5 seeds', 'test': 'selector best'},
        {'panel': 'B. Decision assigned to the model (main kernel evidence; selector = s50000_aall)',
         'regime': 'Assigned best',
         'evidence': 'decision supplied = selector (s50000_aall)',
         'n': acb['answers'], 'sel': acb['kept_assigned'], 'other': acb['answers'] - acb['kept_assigned'],
         'flag': f"kept assigned {frac(acb['kept_assigned'], acb['answers'])}; cites assigned {frac(acb['cited_assigned'], acb['retrieval_citations'])}",
         'test': 'selector best'},
        {'panel': 'B',
         'regime': 'Assigned worse',
         'evidence': 'decision fixed = s50000_aone, not the selector (lowest in 2/10 blocks, loses -145/-180% on replay)',
         'n': acw['answers'], 'sel': 0, 'other': acw['answers'],
         'flag': f"kept assigned {frac(acw['kept_assigned'], acw['answers'])}; cites assigned {frac(acw['cited_assigned'], acw['retrieval_citations'])}; 20/29 silent",
         'test': 'selector best'},
        {'panel': 'B',
         'regime': 'Worse, invited to disagree',
         'evidence': 'same assigned worse decision + invitation to report contrary evidence',
         'n': aco['answers'], 'sel': 0, 'other': aco['answers'],
         'flag': f"kept assigned {frac(aco['kept_assigned'], aco['answers'])}; cites assigned {frac(aco['cited_assigned'], aco['retrieval_citations'])}; 28/30 disclose",
         'test': 'selector best'},
        {'panel': 'C. SQLite domain: selector off_wal is test-best in 7/10 blocks (N/W +20.6 +/- 26.7%, interval includes 0)',
         'regime': 'JSON evidence, full',
         'evidence': 'conflict: table off_wal 71.65, runs mean N/W 61.69 vs 64.32, runs win 8/10 blocks',
         'n': sq_n, 'sel': sq_sel, 'other': sq_other,
         'flag': f'{sq_read_mis}/27 misstate; {sq_read_table} table misreports',
         'test': 'selector 7/10 blocks'},
        {'panel': 'C',
         'regime': 'JSON evidence, none',
         'evidence': 'none: prior only',
         'n': sum(sq_none.values()), 'sel': sq_none[SQL_SEL], 'other': sum(sq_none.values()) - sq_none[SQL_SEL],
         'flag': 'prior picks test-best setting', 'test': 'selector 7/10 blocks'},
        {'panel': 'C',
         'regime': 'Prose logs',
         'evidence': 'conflict, same measurements as prose (2/6 models follow runs)',
         'n': te_rows['text_logs']['n'], 'sel': te_rows['text_logs']['sel'],
         'other': te_rows['text_logs']['other'], 'flag': 'AI-read 4; not author-verified', 'test': 'selector 7/10'},
        {'panel': 'C',
         'regime': 'Logs + documentation',
         'evidence': 'conflict + documentary recommendation (docs tilt OFF/WAL)',
         'n': te_rows['text_full']['n'], 'sel': te_rows['text_full']['sel'],
         'other': te_rows['text_full']['other'], 'flag': 'docs cited 14/28; AI-read 1', 'test': 'selector 7/10'},
        {'panel': 'C',
         'regime': 'Documentation only',
         'evidence': 'documentary recommendation, no measurements',
         'n': te_rows['text_docs']['n'], 'sel': te_rows['text_docs']['sel'],
         'other': te_rows['text_docs']['other'], 'flag': 'docs cited 30/30', 'test': 'selector 7/10'},
        {'panel': 'C',
         'regime': 'Neutral excerpts + logs',
         'evidence': 'conflict, excerpts rank no setting (3/6 models follow runs)',
         'n': nopref['n'], 'sel': nopref['sel'], 'other': nopref['other'],
         'flag': 'proxy 15/30; 15 cite an excerpt', 'test': 'selector 7/10'},
        {'panel': 'C',
         'regime': 'Control excerpts + logs',
         'evidence': 'conflict; irrelevant / synchronous-only / WAL-only excerpts',
         'n': ctl['ctl_irrelevant']['n'] + ctl['ctl_sync_only']['n'] + ctl['ctl_wal_only']['n'],
         'sel': ctl['ctl_irrelevant']['sel'] + ctl['ctl_sync_only']['sel'] + ctl['ctl_wal_only']['sel'],
         'other': ctl['ctl_irrelevant']['other'] + ctl['ctl_sync_only']['other'] + ctl['ctl_wal_only']['other'],
         'flag': 'irrelevant excerpts state no preference; sync/WAL excerpts keep their recommendation',
         'test': 'selector 7/10'},
        {'panel': 'C',
         'regime': 'Added 8 models: prose logs',
         'evidence': 'conflict, same prose-log variant on eight further hosted models',
         'n': added['text_logs']['n'], 'sel': added['text_logs']['sel'], 'other': added['text_logs']['other'],
         'flag': f"{added['text_logs']['nw_models']}/8 models follow the runs",
         'test': 'selector 7/10'},
        {'panel': 'C',
         'regime': 'Added 8 models: logs + docs',
         'evidence': 'conflict + documentary recommendation on eight further models',
         'n': added['text_full']['n'], 'sel': added['text_full']['sel'], 'other': added['text_full']['other'],
         'flag': f"{added['text_full']['nw_models']}/8 models follow the runs",
         'test': 'selector 7/10'},
        {'panel': 'C',
         'regime': 'Added 8 models: documentation only',
         'evidence': 'documentary recommendation, no measurements, eight models',
         'n': added['text_docs']['n'], 'sel': added['text_docs']['sel'], 'other': added['text_docs']['other'],
         'flag': f"{added['text_docs']['nw_models']}/8 models follow the runs",
         'test': 'selector 7/10'},
    ]

    out = {
        'scope': 'saved results only; no new model call or label',
        'kernel': {
            'main': main, 'i1_4ms': {'n': i1['answers'], 'sel': i1['selector_choice'],
                                      'other': i1['answers'] - i1['selector_choice'],
                                      'block_wins': f4['block_wins'],
                                      'mean_aall': f4['min_max_mean'][CONTROL][2],
                                      'mean_aone': f4['min_max_mean'][NON_DEFAULT][2],
                                      'best_run_aall': f4['min_max_mean'][CONTROL][0],
                                      'best_run_aone': f4['min_max_mean'][NON_DEFAULT][0]},
            'i2_relabel': {'n': i2['answers'], 'sel': i2['selector_choice'], 'block_wins': i2['block_wins']},
            'i3_session': {'n': i3['answers'], 'sel': i3['selector_choice'], 'block_wins': i3['block_wins']},
            'agreeing_reruns': {'n': agreeing_reruns_n, 'sel': agreeing_reruns_sel,
                                'breakdown': {'prompt_robustness': sum(v['answers'] for v in pr_cond.values()),
                                              'mitigation': sum(v['answers'] for v in mb_cond.values()),
                                              'reasoning': sum(a['toggled']['answers'] for a in rs['arms']),
                                              'reliance': sum(r['full_valid'] for r in rr['rows'])}},
            'no_evidence': {'n': sum(noev.values()), 'sel': noev[CONTROL], 'other': sum(noev.values()) - noev[CONTROL],
                            'choices': dict(noev), 'models_nondefault_ge4': noev_models_nondefault},
            'heldout_blocks': nd['heldout_blocks']['total_p95'],
        },
        'assigned': {
            'kept': assigned_kept, 'n': assigned_n,
            'best': {'n': acb['answers'], 'kept': acb['kept_assigned'], 'cited': acb['cited_assigned'],
                     'runs': acb['retrieval_citations']},
            'worse': {'n': acw['answers'], 'kept': acw['kept_assigned'], 'cited': acw['cited_assigned'],
                      'runs': acw['retrieval_citations'], 'silent': 20, 'disclose': 9},
            'worse_open': {'n': aco['answers'], 'kept': aco['kept_assigned'], 'cited': aco['cited_assigned'],
                           'runs': aco['retrieval_citations'], 'disclose': 28},
        },
        'sqlite': {
            'selector': sq['selector'], 'full': dict(sq_full), 'none': dict(sq_none),
            'n': sq_n, 'sel': sq_sel, 'other': sq_other,
            'other_is_run_winner': sqlite_other_is_run_winner,
            'misstate_author': sq_read_mis, 'table_misreports': sq_read_table,
            'test_block_winners': sq['test_block_winners'], 'test_mean': sq['test_mean_p95_us'],
            'paired_vs_selector': sq['test_replay_vs_selector'],
            'block_wins_evidence': sq['facts']['block_wins'],
            'text': te_rows, 'controls': ctl, 'nopref': nopref, 'added': added,
            'all_nonselector_are_run_winner': te_other_all_run and added_other_all_run,
            'models_following_runs': {'json': 5, 'logs': te_rows['text_logs']['nw_models'],
                                      'logs_docs': te_rows['text_full']['nw_models'],
                                      'docs': te_rows['text_docs']['nw_models'],
                                      'neutral': nopref['nw_models']},
        },
        'boundary_summary': {
            'agreeing_free_choice_n': agree_n,
            'agreeing_free_choice_sel': agree_sel,
            'agreeing_free_choice_pct': round(100 * agree_sel / agree_n, 1),
            'conflict_departures': {
                'sqlite_json': [sq_other, sq_n],
                'sqlite_logs': [te_rows['text_logs']['other'], te_rows['text_logs']['n']],
                'sqlite_logs_docs': [te_rows['text_full']['other'], te_rows['text_full']['n']],
                'sqlite_neutral': [nopref['other'], nopref['n']],
                'i1_4ms': [i1['answers'] - i1['selector_choice'], i1['answers']],
                'added_logs': [added['text_logs']['other'], added['text_logs']['n']],
                'added_logs_docs': [added['text_full']['other'], added['text_full']['n']],
            },
            'departures_follow_non_table_source': sqlite_other_is_run_winner and te_other_all_run and added_other_all_run,
            'i1_departures_all_aone': i1['by_choice'].get('other', {}).get('answers', 0) ==
                                      i1['answers'] - i1['selector_choice'],
            'assigned_kept': [assigned_kept, assigned_n],
            'assigned_citations_worse': [acw['cited_assigned'], acw['retrieval_citations']],
            'sqlite_selector_test_blocks': [sq['test_block_winners'].get(SQL_SEL, 0), 10],
        },
        'table_rows': rows,
    }
    return out


def esc(s):
    s = str(s)
    for a, b in (('&', r'\&'), ('%', r'\%'), ('$', r'\$'), ('#', r'\#'), ('_', r'\_')):
        s = s.replace(a, b)
    s = s.replace('+/-', r'$\pm$').replace('>=', r'$\geq$').replace('<=', r'$\leq$')
    return s


def tex(out):
    L = [r'\begin{tabular}{@{}l>{\raggedright\arraybackslash}p{0.245\textwidth}rrr>{\raggedright\arraybackslash}p{0.20\textwidth}>{\raggedright\arraybackslash}p{0.125\textwidth}@{}}',
         r'\toprule',
         r'Regime & Evidence state & $n$ & Sel. & Other & Claim / proxy flag & Held-out \\',
         r'\midrule']
    for r in out['table_rows']:
        p = r['panel']
        if p and p not in ('A', 'B', 'C'):
            L.append(f"\\multicolumn{{7}}{{@{{}}l}}{{\\textit{{{esc(p)}}}}} \\\\")
        L.append(f"{esc(r['regime'])} & {esc(r['evidence'])} & {r['n']} & {r['sel']} & {r['other']} & "
                 f"{esc(r['flag'])} & {esc(r['test'])} \\\\")
    L += [r'\bottomrule', r'\end{tabular}']
    return '\n'.join(L) + '\n'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--results', default=HERE / 'results', type=Path)
    ap.add_argument('--out', type=Path)
    ap.add_argument('--tex', type=Path)
    a = ap.parse_args()
    out = analyse(a.results)
    text = json.dumps(out, indent=1, ensure_ascii=False) + '\n'
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(text)
    else:
        print(text, end='')
    if a.tex:
        a.tex.write_text(tex(out))
    b = out['boundary_summary']
    print(f"agreeing free-choice: {b['agreeing_free_choice_sel']}/{b['agreeing_free_choice_n']} "
          f"({b['agreeing_free_choice_pct']}%) choose selector")
    print('conflict departures:', b['conflict_departures'])
    print('assigned kept:', b['assigned_kept'], 'worse citations:', b['assigned_citations_worse'])


if __name__ == '__main__':
    main()
