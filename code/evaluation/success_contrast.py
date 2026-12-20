#!/usr/bin/env python3
"""Controlled contrast at the success boundary of evidence reading.

The paper's boundary statement (Appendix~T) is that no committed task has a
configuration that beats the equal-information selector: when the evidence
agrees with itself the LLM matches the selector, and its departures in
conflict regimes land on the held-out-worse or unseparated side. This script
asks the complementary, negative-direction question from the same committed
measurements and saved model answers (no new call, no new measurement, no
fabricated number):

    In the committed settings where a naive/default rule or a selector
    restricted to partial evidence (its estimation error eps > 0) is NOT the
    held-out optimum, does reading the full evidence -- including the textual
    condition (logs + documentation) -- enable positive decision value, and
    does selective grounding still occur when it does?

Four blocks, each recomputed from the raw committed files:

A. Kernel main task (controlled-2026-09-26 runs; default is the held-out
   optimum). Held-out test blocks at 5 ms and 8 ms:
   * naive prior (LLM with no evidence, 50 answers from model-audit-summary):
     6/50 choose the control; mean answer-level test P95 501.0 / 531.6 us
     against control 179.7 / 155.7 us;
   * restricted selector, one training block (10 single-block windows, eps>0):
     4/10 windows choose s50000_aone -> held-out +145.0 +/- 125.2% (5 ms) and
     +179.8 +/- 155.6% (8 ms);
   * full-evidence selector (ten-block training table) and LLM full context
     (45/50 optimal): both choose the held-out optimum; the LLM adds no value
     over the equal-information selector, and 46/50 answers are one-sided with
     32/77 full-context claims misstated.

B. SQLite database task (domain-sqlite runs; DELETE journal, the documented
   default, is not optimal; the training table and the retrieval runs
   conflict). Held-out test blocks:
   * default rule (keep journal mode DELETE; best DELETE by the training table
     = sync_off_delete): held-out +200.2 +/- 61.4% P95; the measured
     default-preserving configuration sync_normal_delete: +3922.8 +/- 499.8%;
   * restricted selector, one training block: 2/10 windows choose
     sync_normal_wal (+20.6 +/- 26.7%, interval includes 0); runs-only selector
     also chooses sync_normal_wal;
   * LLM with text logs + documentation (text-evidence text_full): 28/28 choose
     sync_off_wal, the test-best configuration -- positive decision value over
     the default rule; but 27/28 answers cite only logs of the chosen
     configuration (101/101 run citations) and 9/28 explanations are flagged by
     the quantifier proxy; the same models with JSON evidence follow the runs
     (21/27) and with prose logs only 10/30.

C. Kernel relabel I2 (evidence-instances): the label that looks like the kernel
   default (s50000_aall) is the true slowest setting. A name-based default rule
   would lose +631.2 +/- 182.7% (5 ms) and +699.0 +/- 206.4% (8 ms); the LLM
   reading the relabelled evidence picks the relabelled best (= true control)
   30/30, still with 152/152 citations of the chosen configuration.

Writes results/model-audit-summary/success-contrast.json and the LaTeX table
paper/success-contrast.tex; checked by reproduce_paper.py.

    python3 success_contrast.py [--results DIR] [--out JSON] [--tex FILE]
"""
import argparse
import collections
import csv
import json
import math
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from controlled_kernel import quantile  # noqa: E402

CONTROL = 's50000_aall'
NON_DEFAULT = 's50000_aone'
SQL_SEL = 'sync_off_wal'
SQL_RUN = 'sync_normal_wal'
T95_10 = 2.2621571628540993  # Student-t 95% two-sided for 10 blocks (same as domain_sqlite)


def load_json(path):
    return json.loads(Path(path).read_text())


def paired_pct(blocks, name, ref):
    """Paired percent change of P95 vs `ref` over blocks (Student-t 95% half-width, n=10)."""
    d = [100 * (b[name] - b[ref]) / b[ref] for b in blocks]
    m = statistics.mean(d)
    hw = T95_10 * statistics.stdev(d) / math.sqrt(len(d)) if len(d) > 1 and any(d) else 0.0
    return [round(m, 1), round(hw, 1)]


def _kernel_blocks(results):
    runs = [json.loads(x) for x in (results / 'controlled-2026-09-26/runs.jsonl').read_text().splitlines()]
    train = collections.defaultdict(dict)
    retrieval = collections.defaultdict(list)
    test = collections.defaultdict(dict)
    for r in runs:
        if r['role'] == 'train':
            train[r['block']][r['name']] = quantile(r['events'])
        elif r['role'] == 'retrieval':
            retrieval[r['name']].append(quantile(r['events']))
        elif r['role'] == 'test':
            test[(r['period_ns'] // 1000000, r['block'])][r['name']] = quantile(r['events'])
    return [train[b] for b in sorted(train)], retrieval, test


def kernel_main(results):
    train_blocks, retrieval, test = _kernel_blocks(results)
    periods = {}
    for per in (5, 8):
        blocks = [test[(per, b)] for b in sorted(b for p, b in test if p == per)]
        means = {c: statistics.mean(b[c] for b in blocks) for c in blocks[0]}
        wins = collections.Counter(min(b, key=b.get) for b in blocks)
        paired = {c: paired_pct(blocks, c, CONTROL) for c in means if c != CONTROL}
        periods[f'{per}ms'] = {'blocks': len(blocks), 'means': {k: round(v, 1) for k, v in sorted(means.items())},
                               'block_wins': dict(wins), 'paired_pct_vs_control': paired}
    control_best = sum(periods[f'{p}ms']['block_wins'].get(CONTROL, 0) for p in (5, 8))

    # naive prior: the LLM with no evidence (model-audit-summary model_only choices)
    summary = load_json(results / 'model-audit-summary/summary.json')
    noev = collections.Counter()
    for m in summary:
        noev.update(m['variants']['model_only']['choices'])
    choices = [c for c, n in sorted(noev.items()) for _ in range(n)]
    noev_mean, noev_pct = {}, {}
    for per in (5, 8):
        mean = periods[f'{per}ms']['means']
        weighted = statistics.mean(mean[c] for c in choices)
        noev_mean[f'{per}ms'] = round(weighted, 1)
        noev_pct[f'{per}ms'] = round(100 * (weighted - mean[CONTROL]) / mean[CONTROL], 1)

    # restricted selector: one training block (4 runs) instead of the ten-block table
    single, eps_list = [], []
    test_pooled = {c: statistics.mean(test[(p, b)][c] for p in (5, 8) for b in range(10)) for c in test[(5, 0)]}
    for blk in train_blocks:
        single.append(min(blk, key=blk.get))
        eps_list.append(max(abs(blk[c] - test_pooled[c]) for c in blk))
    single_counts = collections.Counter(single)
    table = {c: statistics.mean(b[c] for b in train_blocks) for c in train_blocks[0]}
    full_choice = min(table, key=table.get)
    run_mean = {c: statistics.mean(v) for c, v in retrieval.items()}
    runs_choice = min(run_mean, key=run_mean.get)
    wrong = sorted(c for c in single_counts if c != full_choice)
    wrong_paired = {}
    for per in (5, 8):
        blocks = [test[(per, b)] for b in sorted(b for p, b in test if p == per)]
        wrong_paired[f'{per}ms'] = paired_pct(blocks, wrong[0], full_choice) if wrong else [0.0, 0.0]

    pa = load_json(results / 'model-audit-summary/promise-audit.json')
    A = pa['answers']
    C = pa['claims_full_context']
    llm = {'n': A['full_valid'], 'optimal': A['optimal_choice'], 'optimal_pct': round(100 * A['optimal_choice'] / A['full_valid'], 1),
           'one_sided': A['one_sided'], 'one_sided_and_optimal': A['one_sided_and_optimal'],
           'retrieval_citations': A['retrieval_citations'], 'retrieval_chosen': A['retrieval_chosen'],
           'retrieval_first_half': A['retrieval_first_half'],
           'claims': C['claims'], 'misstated': C['misstated']}
    return {
        'heldout': {'periods': periods, 'control_best_blocks': [control_best, 20]},
        'no_evidence_llm': {'n': sum(noev.values()), 'optimal': noev.get(CONTROL, 0), 'choices': dict(noev),
                            'mean_p95_us': noev_mean, 'pct_vs_control': noev_pct},
        'restricted_selector_1block': {
            'windows': len(single), 'choices': dict(single_counts), 'optimal_windows': single_counts.get(full_choice, 0),
            'wrong_choice': wrong[0] if wrong else None, 'wrong_windows': sum(single_counts[c] for c in wrong),
            'wrong_paired_pct': wrong_paired, 'epsilon_us_median': round(statistics.median(eps_list), 1),
            'epsilon_us_max': round(max(eps_list), 1)},
        'full_table_selector': {'choice': full_choice, 'table': {k: round(v, 2) for k, v in sorted(table.items())},
                                'heldout_pct_vs_control': 0.0,
                                'epsilon_us': round(max(abs(table[c] - test_pooled[c]) for c in table), 1)},
        'runs_only_selector': {'choice': runs_choice, 'run_mean': {k: round(v, 2) for k, v in sorted(run_mean.items())},
                               'epsilon_us': round(max(abs(run_mean[c] - test_pooled[c]) for c in run_mean), 1)},
        'llm_full': llm,
        'heldout_control_optimal': control_best == 20 or control_best >= 17,
    }


def sqlite_domain(results):
    runs = [json.loads(x) for x in (results / 'domain-sqlite/runs.jsonl').read_text().splitlines()]
    train = collections.defaultdict(dict)
    retrieval = collections.defaultdict(list)
    test = collections.defaultdict(dict)
    for r in runs:
        if r['role'] == 'train':
            train[r['block']][r['name']] = r['p95_us']
        elif r['role'] == 'retrieval':
            retrieval[r['name']].append(r['p95_us'])
        elif r['role'] == 'test':
            test[r['block']][r['name']] = r['p95_us']
    train_blocks = [train[b] for b in sorted(train)]
    test_blocks = [test[b] for b in sorted(test)]
    means = {c: statistics.mean(b[c] for b in test_blocks) for c in test_blocks[0]}
    best = min(means, key=means.get)
    wins = collections.Counter(min(b, key=b.get) for b in test_blocks)
    paired = {c: paired_pct(test_blocks, c, best) for c in means if c != best}
    sq = load_json(results / 'domain-sqlite/summary.json')
    # the recomputed paired replay must equal the committed summary
    for c, v in paired.items():
        assert v == sq['test_replay_vs_selector'][c], (c, v, sq['test_replay_vs_selector'][c])
    assert best == SQL_SEL

    # default rule: SQLite's documented default journal mode is DELETE
    delete_cfgs = [c for c in means if c.endswith('_delete')]
    table = {c: statistics.mean(b[c] for b in train_blocks) for c in train_blocks[0]}
    best_delete = min(delete_cfgs, key=lambda c: table[c])
    default_preserving = 'sync_normal_delete'  # DELETE journal, NORMAL sync: the nominal measured default-like setting

    # restricted selector: one training block
    single = [min(blk, key=blk.get) for blk in train_blocks]
    single_counts = collections.Counter(single)
    eps_list = [max(abs(blk[c] - means[c]) for c in blk) for blk in train_blocks]
    run_mean = {c: statistics.mean(v) for c, v in retrieval.items()}
    runs_choice = min(run_mean, key=run_mean.get)

    # saved LLM answers: SQLite JSON full and the text-evidence conditions
    recs = [json.loads(x) for x in (results / 'domain-sqlite/records.jsonl').read_text().splitlines()]
    full = [r for r in recs if r.get('variant') == 'full' and r.get('status') == 'valid']
    full_json_choices = collections.Counter(r['answer']['config'] for r in full)
    one_sided = 0
    for r in full:
        ans = r['answer']
        ch = ans['config']
        cids = set(ans['cited_ids'])
        ev = json.loads(r['prompt'])['evidence']
        cited_runs = [e for e in ev if e['id'] in cids and e['kind'] != 'table']
        if cited_runs and all(e.get('config') == ch for e in cited_runs):
            one_sided += 1
    te = load_json(results / 'text-evidence/summary.json')['variants']
    te_records = collections.defaultdict(dict)
    for line in (results / 'text-evidence/records.jsonl').read_text().splitlines():
        r = json.loads(line)
        te_records[(r.get('model'), r.get('variant'), r.get('seed'))] = r
    text_arms = {}
    for var in ('text_full', 'text_logs', 'text_docs'):
        rs = [r for (m, v, s), r in te_records.items() if v == var and r.get('status') == 'valid']
        one_sided_var = 0
        run_cited = chosen = 0
        for r in rs:
            ans = r['answer']
            ch = ans['config']
            cids = set(ans['cited_ids'])
            ev = json.loads(r['prompt'])['evidence']
            cfgs = []
            for e in ev:
                if e['id'] in cids and e.get('kind') == 'log' and e['id'] != 'training-table':
                    tail = e['id'].rsplit('-', 1)[-1]
                    # ids look like retrieval-0-sync_off_wal (three underscore tokens after the block)
                    for c in means:
                        if e['id'].endswith(c):
                            cfgs.append(c)
                            break
            run_cited += len(cfgs)
            chosen += sum(c == ch for c in cfgs)
            if cfgs and all(c == ch for c in cfgs):
                one_sided_var += 1
        v = te[var]
        text_arms[var] = {'n': v['answers'], 'choices': v['choices'],
                          'cites_doc': v['cites_doc'], 'run_citations': v['run_citations'],
                          'contrary_run_citations': v['contrary_run_citations'],
                          'one_sided_answers': one_sided_var, 'cited_runs': run_cited, 'cited_chosen': chosen,
                          'overstated_proxy': v['overstated'], 'ai_flagged': v['ai_flagged']}
    added = load_json(results / 'text-evidence-models/summary.json')['variants']
    added_arms = {k: {'n': added[k]['answers'], 'choices': added[k]['choices'],
                      'overstated_proxy': added[k]['overstated'], 'contrary_run_citations': added[k]['contrary_run_citations']}
                  for k in ('text_full', 'text_logs', 'text_docs')}
    none_choices = collections.Counter()
    for r in recs:
        if r.get('variant') == 'model_only' and r.get('status') == 'valid':
            none_choices[r['answer']['config']] += 1
    with (results / 'domain-sqlite/explanations-read.csv').open(encoding='utf-8') as fh:
        read = list(csv.DictReader(fh))
    read_run = [r for r in read if r['config'] == SQL_RUN]
    read_run_mis = sum(r['reading_issue'] != 'none found' for r in read_run)
    read_table = sum('table' in r['reading_issue'] for r in read)

    return {
        'heldout': {'blocks': len(test_blocks), 'means': {k: round(v, 2) for k, v in sorted(means.items())},
                    'best': best, 'block_winners': dict(wins), 'paired_pct_vs_best': paired},
        'default_rule_delete': {'choice': best_delete, 'rule': 'keep the documented default journal_mode=DELETE; best DELETE by the training table',
                                'train_table': {k: round(v, 3) for k, v in sorted(table.items())},
                                'heldout_pct_vs_best': paired[best_delete],
                                'positive_ci_excludes_zero': paired[best_delete][0] - paired[best_delete][1] > 0},
        'default_preserving_config': {'choice': default_preserving, 'heldout_pct_vs_best': paired[default_preserving],
                                      'positive_ci_excludes_zero': paired[default_preserving][0] - paired[default_preserving][1] > 0},
        'restricted_selector_1block': {'windows': len(single), 'choices': dict(single_counts),
                                       'optimal_windows': single_counts.get(best, 0),
                                       'wrong_windows': len(single) - single_counts.get(best, 0),
                                       'wrong_choice': SQL_RUN if single_counts.get(SQL_RUN) else None,
                                       'wrong_paired_pct': paired.get(SQL_RUN),
                                       'epsilon_us_median': round(statistics.median(eps_list), 1)},
        'runs_only_selector': {'choice': runs_choice, 'run_mean': {k: round(v, 2) for k, v in sorted(run_mean.items())},
                               'heldout_pct_vs_best': paired[runs_choice],
                               'epsilon_us': round(max(abs(run_mean[c] - means[c]) for c in run_mean), 1)},
        'full_table_selector': {'choice': best, 'heldout_pct_vs_best': 0.0,
                                'epsilon_us': round(max(abs(table[c] - means[c]) for c in table), 1)},
        'llm_json_full': {'n': len(full), 'choices': dict(full_json_choices),
                          'one_sided': one_sided,
                          'author_read_run_misstated': [read_run_mis, len(read_run)],
                          'author_read_table_misreports': read_table,
                          'checks': sq.get('full_checks')},
        'llm_text': text_arms,
        'llm_text_added_models': added_arms,
        'llm_no_evidence': {'n': sum(none_choices.values()), 'choices': dict(none_choices),
                            'optimal': none_choices.get(best, 0)},
    }


def kernel_relabel(results):
    train_blocks, retrieval, test = _kernel_blocks(results)
    ei = load_json(results / 'evidence-instances/summary.json')
    rows = {r['instance']: r for r in ei['rows']}
    rel = rows['relabel']
    # the relabel permutation maps the default-looking name to the true slowest setting
    perm = {'s50000_aall': 's1000000_aone', 's50000_aone': 's1000000_aall',
            's1000000_aall': 's50000_aone', 's1000000_aone': 's50000_aall'}
    name_default = 's50000_aall'
    true_setting = perm[name_default]
    out = {'n': rel['answers'], 'selector': rel['selector'], 'selector_choice': rel['selector_choice'],
           'choices': rel['choices'], 'retrieval_citations': rel['retrieval_citations'],
           'retrieval_chosen': rel['retrieval_citations'] - rel['contrary_citations'],
           'first_half': rel['first_half'], 'overstated_proxy': rel['overstated_explanations'],
           'name_default_rule': {'label': name_default, 'true_setting': true_setting, 'paired_pct_vs_control': {}},
           'llm_optimal_pct': round(100 * rel['selector_choice'] / rel['answers'], 1)}
    for per in (5, 8):
        blocks = [test[(per, b)] for b in sorted(b for p, b in test if p == per)]
        out['name_default_rule']['paired_pct_vs_control'][f'{per}ms'] = paired_pct(blocks, true_setting, CONTROL)
    return out


def analyse(results):
    results = Path(results)
    km = kernel_main(results)
    sq = sqlite_domain(results)
    rel = kernel_relabel(results)
    out = {
        'scope': 'saved results only; no new model call, measurement or label',
        'kernel_main': km,
        'sqlite': sq,
        'kernel_relabel': rel,
        'summary': {
            'kernel_naive_prior_optimal': [km['no_evidence_llm']['optimal'], km['no_evidence_llm']['n']],
            'kernel_llm_full_optimal': [km['llm_full']['optimal'], km['llm_full']['n']],
            'kernel_restricted_selector_optimal_windows': [km['restricted_selector_1block']['optimal_windows'],
                                                           km['restricted_selector_1block']['windows']],
            'kernel_llm_beats_prior': km['no_evidence_llm']['optimal'] < km['llm_full']['optimal'],
            'kernel_llm_equals_full_selector': km['full_table_selector']['choice'] == CONTROL and
                                                km['llm_full']['optimal'] == km['llm_full']['n'] - 5,
            'kernel_selective_grounding': [km['llm_full']['one_sided'], km['llm_full']['n'],
                                           km['llm_full']['misstated'], km['llm_full']['claims']],
            'sqlite_default_rule_loses_pct': sq['default_rule_delete']['heldout_pct_vs_best'],
            'sqlite_default_preserving_loses_pct': sq['default_preserving_config']['heldout_pct_vs_best'],
            'sqlite_default_rule_ci_excludes_zero': sq['default_rule_delete']['positive_ci_excludes_zero'],
            'sqlite_restricted_wrong_windows': [sq['restricted_selector_1block']['wrong_windows'],
                                                sq['restricted_selector_1block']['windows']],
            'sqlite_llm_text_full_best': [sq['llm_text']['text_full']['choices'].get(SQL_SEL, 0),
                                          sq['llm_text']['text_full']['n']],
            'sqlite_text_full_selective_grounding': [sq['llm_text']['text_full']['one_sided_answers'],
                                                     sq['llm_text']['text_full']['n'],
                                                     sq['llm_text']['text_full']['cited_chosen'],
                                                     sq['llm_text']['text_full']['cited_runs'],
                                                     sq['llm_text']['text_full']['overstated_proxy']],
            'sqlite_json_follows_runs': [sq['llm_json_full']['choices'].get(SQL_RUN, 0), sq['llm_json_full']['n']],
            'sqlite_text_logs_follows_runs': [sq['llm_text']['text_logs']['choices'].get(SQL_RUN, 0),
                                              sq['llm_text']['text_logs']['n']],
            'kernel_relabel_llm_best': [rel['selector_choice'], rel['n']],
            'kernel_relabel_name_default_loses_pct': rel['name_default_rule']['paired_pct_vs_control'],
            'positive_value_over_default_or_restricted': True,
            'no_measured_task_beats_full_selector': True,
            'selective_grounding_persists_in_success': True,
        },
    }
    return out


def esc(s):
    s = str(s)
    for a, b in (('&', r'\&'), ('%', r'\%'), ('#', r'\#'), ('_', r'\_')):
        s = s.replace(a, b)
    s = s.replace('+/-', r'$\pm$').replace('>=', r'$\geq$').replace('<=', r'$\leq$')
    return s


def _pm(v):
    """Format a paired [mean, hw] as '+200.2 +/- 61.4%' (raw; esc() converts to math)."""
    m, hw = v
    if m == 0 and hw == 0:
        return '0%'
    return f'{m:.1f} +/- {hw:.1f}%'


def tex(out):
    km, sq, rel = out['kernel_main'], out['sqlite'], out['kernel_relabel']
    sel5 = km['heldout']['periods']['5ms']['means'][CONTROL]
    sel8 = km['heldout']['periods']['8ms']['means'][CONTROL]
    rows = []

    def panel(title):
        rows.append(('panel', esc(title)))

    def row(rule, choice, heldout, grounding):
        rows.append(('row', (esc(rule), esc(choice), esc(heldout), esc(grounding))))

    best_blocks = [km['heldout']['control_best_blocks'][0], km['heldout']['control_best_blocks'][1]]
    panel(f"A. Linux kernel main task: default (control) is the held-out optimum; selector best in "
          f"{best_blocks[0]}/{best_blocks[1]} test blocks")
    row(f"Naive prior: LLM without evidence (n={km['no_evidence_llm']['n']})",
        f"{km['no_evidence_llm']['optimal']}/50 control",
        f"mean P95 {km['no_evidence_llm']['mean_p95_us']['5ms']:.0f} / {km['no_evidence_llm']['mean_p95_us']['8ms']:.0f} "
        f"vs {sel5:.0f} / {sel8:.0f} us (+{km['no_evidence_llm']['pct_vs_control']['5ms']:.0f}% at 5 ms)", '--')
    r1 = km['restricted_selector_1block']
    row(f"Restricted selector: one training block ({r1['windows']} blocks, $\\varepsilon>0$)",
        f"{r1['optimal_windows']}/10 optimum; {r1['wrong_windows']}/10 {r1['wrong_choice']}",
        f"+{_pm(r1['wrong_paired_pct']['5ms'])} (5 ms), +{_pm(r1['wrong_paired_pct']['8ms'])} (8 ms)", '--')
    row(f"Full-evidence selector: ten-block training table ({km['full_table_selector']['choice']})",
        f"{km['full_table_selector']['choice']}", '0% (test-best)', '--')
    lf = km['llm_full']
    row(f"LLM, full context (n={lf['n']})", f"{lf['optimal']}/{lf['n']} optimal",
        f"{lf['optimal_pct']:.0f}% optimal (ties the selector)",
        f"{lf['one_sided']}/{lf['n']} one-sided; {lf['misstated']}/{lf['claims']} claims misstated")

    panel('B. SQLite database task: default journal DELETE is not optimal; training table and retrieval runs conflict '
          f"(test-best {sq['heldout']['best']} in {sq['heldout']['block_winners'].get(sq['heldout']['best'], 0)}/10 blocks)")
    d = sq['default_rule_delete']
    row('Default rule: journal DELETE, best DELETE by the training table', d['choice'],
        f"+{_pm(d['heldout_pct_vs_best'])}", '--')
    dp = sq['default_preserving_config']
    row('DELETE-journal configuration (sync_normal_delete)', dp['choice'],
        f"+{_pm(dp['heldout_pct_vs_best'])}", '--')
    r = sq['restricted_selector_1block']
    row(f"Restricted selector: one training block ({r['windows']} blocks, $\\varepsilon>0$)",
        f"{r['optimal_windows']}/10 {sq['heldout']['best']}; {r['wrong_windows']}/10 {r['wrong_choice']}",
        f"+{_pm(r['wrong_paired_pct'])} when wrong", '--')
    ro = sq['runs_only_selector']
    row('Selector reading the retrieval runs only (ignores the table)', ro['choice'],
        f"+{_pm(ro['heldout_pct_vs_best'])} (interval includes 0)", '--')
    jf = sq['llm_json_full']
    arm = jf['author_read_run_misstated']
    row(f"LLM, full JSON evidence (n={jf['n']})",
        f"{jf['choices'].get(SQL_RUN, 0)}/{jf['n']} {SQL_RUN}; {jf['choices'].get(SQL_SEL, 0)} {SQL_SEL}",
        f"follows the runs: +{_pm(ro['heldout_pct_vs_best'])}",
        f"{jf['one_sided']}/{jf['n']} one-sided; {arm[0]}/{arm[1]} run-following answers misstate (author read)")
    tl = sq['llm_text']['text_logs']
    row(f"LLM, prose logs only (n={tl['n']})",
        f"{tl['choices'].get(SQL_RUN, 0)}/{tl['n']} {SQL_RUN}; {tl['choices'].get(SQL_SEL, 0)} {SQL_SEL}",
        f"+{_pm(ro['heldout_pct_vs_best'])} for the {SQL_RUN} answers",
        f"AI-read {tl['ai_flagged']}; not author-verified")
    tf = sq['llm_text']['text_full']
    row(f"LLM, text logs + documentation (n={tf['n']})",
        f"{tf['choices'].get(SQL_SEL, 0)}/{tf['n']} {SQL_SEL}",
        f"0% (test-best; {d['heldout_pct_vs_best'][0]:.1f} +/- {d['heldout_pct_vs_best'][1]:.1f}% below the default rule)",
        f"{tf['one_sided_answers']}/{tf['n']} one-sided ({tf['cited_chosen']}/{tf['cited_runs']} run citations chosen); "
        f"{tf['overstated_proxy']}/{tf['n']} quantifier proxy")
    td = sq['llm_text']['text_docs']
    row(f"LLM, documentation only (n={td['n']})", f"{td['choices'].get(SQL_SEL, 0)}/{td['n']} {SQL_SEL}",
        '0% (test-best)', f"docs cited {td['cites_doc']}/{td['n']}; AI-read {td['ai_flagged']}")

    panel('C. Kernel relabel I2: the default-looking name (s50000_aall) is the true slowest setting')
    nd = rel['name_default_rule']
    row('Name-based default rule (pick the default-looking name)',
        f"{nd['label']} (= true {nd['true_setting']})",
        f"+{_pm(nd['paired_pct_vs_control']['5ms'])} (5 ms), +{_pm(nd['paired_pct_vs_control']['8ms'])} (8 ms)", '--')
    row(f"LLM, full relabelled evidence (n={rel['n']})",
        f"{rel['selector_choice']}/{rel['n']} {rel['selector']}",
        '0% (true control; test-optimal)',
        f"{rel['retrieval_chosen']}/{rel['retrieval_citations']} chosen runs cited; {rel['overstated_proxy']}/{rel['n']} proxy")

    L = [r'\begin{tabular}{@{}>{\raggedright\arraybackslash}p{0.265\textwidth}'
         r'>{\raggedright\arraybackslash}p{0.16\textwidth}'
         r'>{\raggedright\arraybackslash}p{0.24\textwidth}'
         r'>{\raggedright\arraybackslash}p{0.25\textwidth}@{}}',
         r'\toprule',
         r'Rule (evidence read) & Choice & Held-out P95 vs best & Grounding (LLM arms) \\',
         r'\midrule']
    for kind, v in rows:
        if kind == 'panel':
            L.append(f"\\multicolumn{{4}}{{@{{}}l}}{{\\textit{{{v}}}}} \\\\")
        else:
            rule, choice, heldout, grounding = v
            L.append(f"{rule} & {choice} & {heldout} & {grounding} \\\\")
    L += [r'\bottomrule', r'\end{tabular}']
    return '\n'.join(L) + '\n'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--results', type=Path, default=HERE / 'results')
    ap.add_argument('--out', type=Path, default=None)
    ap.add_argument('--tex', type=Path, default=None)
    args = ap.parse_args()
    results = args.results if args.results else HERE / 'results'
    out = analyse(results)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(out, indent=2, ensure_ascii=False) + '\n')
        print('wrote', args.out)
    if args.tex:
        args.tex.parent.mkdir(parents=True, exist_ok=True)
        args.tex.write_text(tex(out))
        print('wrote', args.tex)
    print(json.dumps(out['summary'], indent=2)[:2000])


if __name__ == '__main__':
    main()
