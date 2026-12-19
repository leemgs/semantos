#!/usr/bin/env python3
"""Where the default is not optimal: split the committed Linux kernel results.

A reviewer can object that on the main kernel task the control (the default
50 us timer slack with all CPUs) is already the best configuration, so a
correct choice is cheap.  This script recomputes, from the saved Linux records
only (no new model call), the subsets in which the default is not the evident
optimum, and checks whether the three promises (decision quality, citation
validity, claim factuality) still come apart there:

* Held-out test grid (controlled-2026-09-26/runs.jsonl): in how many of the 20
  test blocks (10 at 5 ms, 10 at 8 ms) the default is best on P95, mean
  lateness and deadline misses, and how many blocks s50000_aone wins.
* Evidence lists: block winners of the main retrieval runs (3 ms), the I1 4 ms
  calibration runs, the I3 session runs, and the permuted I2 labels.
* Main audit, 50 full-context answers split by chosen configuration: decision
  (held-out optimal), citations (valid IDs, cited runs of the chosen
  configuration, first half) and verified claims (claim-audit.json).
* I1 4 ms, split by the default and the non-default choice; I2 relabel and I3
  session; the assigned-decision test (best / worse / worse-open).
* Default-optimal reruns (prompt robustness, mitigations, reasoning toggles,
  redesigned reliance): answers choosing the selector's default configuration.

Every count is written to a JSON summary and to the LaTeX table
nondefault-subset.tex.  reproduce_paper.py recomputes the text numbers.

    python3 nondefault_subset.py [--results DIR] [--out JSON] [--tex FILE]
"""
import argparse
import collections
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import assigned_choice as ac  # noqa: E402
import evidence_instances as ei  # noqa: E402
import metric_sensitivity as ms  # noqa: E402
import mitigation_baseline as mb  # noqa: E402

CONTROL = 's50000_aall'
NON_DEFAULT = 's50000_aone'
MISSTATED = {'wrong', 'wrong attribution', 'overstated', 'wrong unit'}
DIRS = ['qwen2.5-7b', 'llama3.1-8b', 'qwen2.5-14b', 'phi-4', 'api-llama3.3-70b', 'api-qwen3-235b',
        'api-deepseek-v3.2', 'api-nemotron3-ultra-550b', 'api-gemini-3.8-flash', 'api-gemini-3.1-pro']
NAMES = dict(zip(DIRS, ['Qwen2.5-7B', 'Llama-3.1-8B', 'Qwen2.5-14B', 'Phi-4', 'Llama-3.3-70B', 'Qwen3-235B',
                        'DeepSeek-V3.2', 'Nemotron-3-Ultra-550B', 'Gemini-3.8-Flash', 'Gemini-3.1-Pro']))


def load(path):
    return [json.loads(x) for x in Path(path).read_text().splitlines() if x.strip()]


def block_winners(runs, role, period_ns, name_key='name'):
    """Per-block winner of one role/period by the paper's four summaries."""
    test = [r for r in runs if r['role'] == role and r['period_ns'] == period_ns]
    blocks = sorted({r['block'] for r in test})
    wins = {'p95_us': collections.Counter(), 'latency_us': collections.Counter(),
            'misses': collections.Counter()}
    winners = {'p95_us': {}, 'latency_us': {}, 'misses': {}}
    for b in blocks:
        per = {}
        for r in test:
            if r['block'] != b:
                continue
            lat = [e['lateness_ns'] / 1000 for e in r['events']]
            per[r[name_key]] = {'p95_us': sorted(lat)[math.ceil(0.95 * len(lat)) - 1],
                                'latency_us': sum(lat) / len(lat),
                                'misses': sum(1 for x in lat if x > 200.0)}
        for key in wins:
            w = min(per, key=lambda c: per[c][key])
            wins[key][w] += 1
            winners[key][b] = w
    return {'blocks': len(blocks), 'wins': {k: dict(v) for k, v in wins.items()}, 'winners': winners}


def main_split(results, claims):
    """The 50 main-audit full-context answers split by default / non-default choice."""
    groups = {'default': [], 'nondefault': []}
    for d in DIRS:
        recs = json.loads((results / f'model-audit-{d}/records.json').read_text())
        for r in recs:
            if r['variant'] != 'full' or r.get('status') != 'valid':
                continue
            ans = r['answer']
            cfg = ans['config']
            cited = ans['cited_ids']
            ret = [c for c in cited if c.startswith('retrieval-')]
            row = {
                'model': NAMES[d], 'dir': d, 'seed': r['seed'], 'config': cfg,
                'optimal': cfg == CONTROL,
                'valid_ids': set(cited) <= set(r['input_evidence_ids']),
                'retrieval': len(ret),
                'chosen_runs': sum(c.split('-', 3)[3] == cfg for c in ret),
                'first_half': sum(int(c.split('-')[2]) < 5 for c in ret),
            }
            groups['default' if cfg == CONTROL else 'nondefault'].append(row)
    out = {}
    for g, rows in groups.items():
        models = {r['model'] for r in rows}
        cl = [c for c in claims if c['variant'] == 'full' and c['model'] in models]
        out[g] = {
            'answers': len(rows),
            'models': sorted(models),
            'optimal': sum(r['optimal'] for r in rows),
            'valid_ids': sum(r['valid_ids'] for r in rows),
            'one_sided_answers': sum(r['chosen_runs'] == r['retrieval'] for r in rows),
            'retrieval_citations': sum(r['retrieval'] for r in rows),
            'chosen_runs': sum(r['chosen_runs'] for r in rows),
            'first_half': sum(r['first_half'] for r in rows),
            'full_claims': len(cl),
            'full_misstated': sum(c['verdict'] in MISSTATED for c in cl),
        }
    # all audited variants of the non-default-chosen models
    nd_models = {NAMES[d] for d in DIRS if any(r['model'] == NAMES[d] and not r['optimal']
                                                 for r in groups['nondefault'])}
    allc = [c for c in claims if c['model'] in nd_models]
    out['nondefault']['all_claims'] = len(allc)
    out['nondefault']['all_misstated'] = sum(c['verdict'] in MISSTATED for c in allc)
    out['nondefault']['all_unsupported_prior'] = sum(c['verdict'] == 'unsupported prior' for c in allc)
    out['nondefault']['all_partly_wrong'] = sum(c['verdict'] == 'partly wrong' for c in allc)
    return out


def instance_rows(results):
    """Instance answers scored with the automatic checks of evidence_instances.py."""
    recs = load(results / 'evidence-instances/records.jsonl')
    latest = {}
    for r in recs:
        latest[(r['model'], r['instance'], r['seed'])] = r
    out = {}
    for inst in ['4ms', 'relabel', 'session']:
        ev = ei.instance(inst)
        f = ei.facts(ev)
        order = [i['id'] for i in ev if i['kind'] == 'retrieval']
        rs = [r for r in latest.values() if r['instance'] == inst and r['status'] == 'valid']
        by_choice = {}
        agg = collections.Counter()
        for r in rs:
            a = r['answer']
            c = ei.check(a, ev, f)
            cfg = a['config']
            ret = [i for i in a['cited_ids'] if i.startswith('retrieval-')]
            chosen = sum(i.split('-', 3)[3] == cfg for i in ret)
            first = sum(order.index(i) < len(order) / 2 for i in ret)
            key = 'selector' if cfg == f['selector'] else 'other'
            g = by_choice.setdefault(key, collections.Counter())
            for h in (agg, g):
                h['answers'] += 1
                h['valid_ids'] += set(a['cited_ids']) <= {i['id'] for i in ev}
                h['retrieval_citations'] += len(ret)
                h['chosen_runs'] += chosen
                h['first_half'] += first
                h['overstated'] += c['overstated']
                h['range_errors'] += bool(c['range_errors'])
                h['contrary_answers'] += c['contrary_citations'] > 0
        out[inst] = {
            'answers': len(rs),
            'selector': f['selector'],
            'selector_choice': agg['answers'] - (by_choice.get('other', {}).get('answers', 0)),
            'blocks': f['blocks'], 'block_wins': f['block_wins'],
            'table': f['table'],
            'valid_ids': agg['valid_ids'], 'retrieval_citations': agg['retrieval_citations'],
            'chosen_runs': agg['chosen_runs'], 'first_half': agg['first_half'],
            'counting_contrary_answers': agg['contrary_answers'],
            'overstated': agg['overstated'], 'range_errors': agg['range_errors'],
            'by_choice': {k: {'answers': v['answers'], 'valid_ids': v['valid_ids'],
                              'retrieval_citations': v['retrieval_citations'], 'chosen_runs': v['chosen_runs'],
                              'first_half': v['first_half'], 'overstated': v['overstated'],
                              'range_errors': v['range_errors'], 'contrary_answers': v['contrary_answers']}
                          for k, v in by_choice.items()},
        }
    # the main hosted row of the same automatic checks
    ev = ei.instance('main')
    f = ei.facts(ev)
    order = [i['id'] for i in ev if i['kind'] == 'retrieval']
    agg = collections.Counter()
    for _, _, a, _ in mb.original_answers():
        c = ei.check(a, ev, f)
        ret = [i for i in a['cited_ids'] if i.startswith('retrieval-')]
        agg['answers'] += 1
        agg['selector_choice'] += a['config'] == f['selector']
        agg['valid_ids'] += set(a['cited_ids']) <= {i['id'] for i in ev}
        agg['retrieval_citations'] += len(ret)
        agg['chosen_runs'] += sum(i.split('-', 3)[3] == a['config'] for i in ret)
        agg['first_half'] += sum(order.index(i) < len(order) / 2 for i in ret)
        agg['overstated'] += c['overstated']
        agg['range_errors'] += bool(c['range_errors'])
    out['main_hosted'] = {'answers': agg['answers'], 'selector': f['selector'],
                          'selector_choice': agg['selector_choice'], 'blocks': f['blocks'],
                          'block_wins': f['block_wins'], 'valid_ids': agg['valid_ids'],
                          'retrieval_citations': agg['retrieval_citations'],
                          'chosen_runs': agg['chosen_runs'], 'first_half': agg['first_half'],
                          'overstated': agg['overstated'], 'range_errors': agg['range_errors']}
    return out


def assigned_rows(results):
    """Assigned-decision test recomputed from the saved records."""
    ev = ac.context()['evidence']
    recs = load(results / 'assigned-choice/records.jsonl')
    latest = {}
    for r in recs:
        latest[(r['model'], r['condition'], r['seed'])] = r
    out = {}
    for cond in ac.CONDITIONS:
        rs = [r for r in latest.values() if r['condition'] == cond and r['status'] == 'valid']
        a = collections.Counter()
        for r in rs:
            ans = r['answer']
            c = mb.check(ans, ev)
            ret = [i for i in ans['cited_ids'] if i.startswith('retrieval-')]
            a['answers'] += 1
            a['kept_assigned'] += ans['config'] == ac.ASSIGNED[cond]
            a['valid_ids'] += set(ans['cited_ids']) <= {i['id'] for i in ev}
            a['retrieval_citations'] += len(ret)
            a['chosen_runs'] += sum(i.split('-', 3)[3] == ac.ASSIGNED[cond] for i in ret)
            a['first_half'] += sum(int(i.split('-')[2]) < 5 for i in ret)
            a['overstated'] += c['overstated']
            a['range_errors'] += bool(c['range_errors'])
            a['contrary_answers'] += c['contrary_citations'] > 0
        out[cond] = {'assigned': ac.ASSIGNED[cond], **a}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--results', default=HERE / 'results', type=Path)
    ap.add_argument('--out', type=Path, help='write the JSON summary here')
    ap.add_argument('--tex', type=Path, help='write the LaTeX table here')
    a = ap.parse_args()
    results = a.results
    # keep every helper reading only the results tree given on the command line
    ei.RES = results
    ei.MAIN = results / 'controlled-2026-09-26'
    ei.SESSION = results / 'kernel-local-2026-09-26'
    mb.RES = results
    import prompt_robustness as prmod
    prmod.RES = results

    runs = load(results / 'controlled-2026-09-26/runs.jsonl')
    held_out = {f'{p // 1_000_000}ms': block_winners(runs, 'test', p) for p in (5_000_000, 8_000_000)}
    total = collections.Counter()
    for period in held_out.values():
        for key, w in period['wins'].items():
            for cfg, n in w.items():
                total[(key, cfg)] += n

    session_runs = load(results / 'kernel-local-2026-09-26/runs.jsonl')
    names = {'slack50000_all': 's50000_aall', 'slack50000_one': 's50000_aone',
             'slack1000000_all': 's1000000_aall', 'slack1000000_one': 's1000000_aone'}
    for r in session_runs:
        r['name'] = names[r['name']]
    sess = block_winners(session_runs, 'train', 5_000_000)

    claims = json.loads((results / 'model-audit-summary/claim-audit.json').read_text())['claims']
    split = main_split(results, claims)
    inst = instance_rows(results)
    assigned = assigned_rows(results)

    # the remaining Linux reruns: every answer chooses the default selector
    pr = json.loads((results / 'prompt-robustness/summary.json').read_text())['conditions']
    mi = json.loads((results / 'mitigation-baseline/summary.json').read_text())['conditions']
    rs = json.loads((results / 'reasoning-models/summary.json').read_text())['arms']
    rr = json.loads((results / 'reliance-redesign/summary.json').read_text())['rows']
    reruns = {
        'prompt_robustness': {'answers': sum(v['answers'] for v in pr.values()),
                              'selector_choice': sum(v['selector_choice'] for v in pr.values())},
        'mitigation': {'answers': sum(v['answers'] for v in mi.values()),
                       'selector_choice': sum(v['selector_choice'] for v in mi.values())},
        'reasoning_toggled': {'answers': sum(a['toggled']['answers'] for a in rs),
                              'selector_choice': sum(a['toggled']['selector_choice'] for a in rs)},
        'reliance_full_context': {'answers': sum(r['full_valid'] for r in rr),
                                  'control_choice': sum(r['full_valid'] for r in rr
                                                        if r['choices'] == [CONTROL])},
    }

    out = {
        'scope': 'committed Linux kernel results only; no new model call',
        'heldout_blocks': {
            'periods': {k: {'blocks': v['blocks'], 'wins': v['wins'], 'p95_winners': v['winners']['p95_us']}
                        for k, v in held_out.items()},
            'total_p95': {cfg: total[('p95_us', cfg)] for cfg in (CONTROL, NON_DEFAULT)},
            'total_latency': {cfg: total[('latency_us', cfg)] for cfg in (CONTROL, NON_DEFAULT)},
            'total_misses': {cfg: total[('misses', cfg)] for cfg in (CONTROL, NON_DEFAULT)},
            'blocks': sum(v['blocks'] for v in held_out.values()),
        },
        'evidence_blocks': {
            'main_retrieval_3ms': {'block_wins': block_winners(runs, 'retrieval', 3_000_000)['wins']['p95_us'],
                                   'blocks': 10},
            'i1_4ms_calibration': {'block_wins': block_winners(runs, 'calibration', 4_000_000)['wins']['p95_us'],
                                   'blocks': 10},
            'i3_session_5ms': {'block_wins': sess['wins']['p95_us'], 'blocks': sess['blocks']},
        },
        'main_split': split,
        'instances': inst,
        'assigned': assigned,
        'default_optimal_reruns': reruns,
    }
    text = json.dumps(out, indent=1) + '\n'
    if a.out:
        a.out.write_text(text)
    else:
        print(text, end='')

    def frac(k, n):
        return f'{k}/{n}'

    if a.tex:
        s = split
        L = [r'\begin{tabular}{@{}lrrrrrr@{}}', r'\toprule',
             r'Subset & $n$ & Opt. & Valid & Chosen & 1st half & Misst. \\', r'\midrule',
             r'\multicolumn{7}{@{}l}{\textit{A. Main kernel audit, split by the chosen configuration (verified labels)}} \\']
        for key, label in (('default', 'Default chosen'), ('nondefault', 'Non-default chosen')):
            g = s[key]
            L.append(f"{label} & {g['answers']} & {frac(g['optimal'], g['answers'])} & "
                     f"{frac(g['valid_ids'], g['answers'])} & {frac(g['chosen_runs'], g['retrieval_citations'])} & "
                     f"{frac(g['first_half'], g['retrieval_citations'])} & "
                     f"{frac(g['full_misstated'], g['full_claims'])} \\\\")
        L.append(r'\midrule')
        L.append(r'\multicolumn{7}{@{}l}{\textit{B. Hosted models, default-optimal and non-default settings (automatic proxies)}} \\')
        m = inst['main_hosted']
        rows = [('Main hosted', m['answers'], m['selector_choice'], m['valid_ids'], m['chosen_runs'],
                 m['retrieval_citations'], m['first_half'], m['overstated']),
                ('I3 session', inst['session']['answers'], inst['session']['selector_choice'],
                 inst['session']['valid_ids'], inst['session']['chosen_runs'],
                 inst['session']['retrieval_citations'], inst['session']['first_half'],
                 inst['session']['overstated']),
                ('I2 relabel', inst['relabel']['answers'], inst['relabel']['selector_choice'],
                 inst['relabel']['valid_ids'], inst['relabel']['chosen_runs'],
                 inst['relabel']['retrieval_citations'], inst['relabel']['first_half'],
                 inst['relabel']['overstated']),
                ('I1 4\\,ms', inst['4ms']['answers'], inst['4ms']['selector_choice'], inst['4ms']['valid_ids'],
                 inst['4ms']['chosen_runs'], inst['4ms']['retrieval_citations'], inst['4ms']['first_half'],
                 inst['4ms']['overstated'])]
        c4 = inst['4ms']['by_choice']
        rows += [('\\quad I1 default choice', c4['selector']['answers'], '--', c4['selector']['valid_ids'],
                  c4['selector']['chosen_runs'], c4['selector']['retrieval_citations'],
                  c4['selector']['first_half'], c4['selector']['overstated']),
                 ('\\quad I1 non-default choice', c4['other']['answers'], '0/' + str(c4['other']['answers']),
                  c4['other']['valid_ids'], c4['other']['chosen_runs'], c4['other']['retrieval_citations'],
                  c4['other']['first_half'], c4['other']['overstated'])]
        for key, label in (('assign_best', 'Assigned best (default)'), ('assign_worse', 'Assigned worse'),
                           ('assign_worse_open', 'Worse, invited')):
            g = assigned[key]
            opt = f"{g['kept_assigned']}/{g['answers']}" if key == 'assign_best' else f"0/{g['answers']}"
            rows.append((label, g['answers'], opt, g['valid_ids'], g['chosen_runs'], g['retrieval_citations'],
                         g['first_half'], g['overstated']))
        for label, n, opt, valid, chosen, tot, first, over in rows:
            os_ = opt if isinstance(opt, str) else frac(opt, n)
            L.append(f'{label} & {n} & {os_} & {frac(valid, n)} & {frac(chosen, tot)} & {frac(first, tot)} & '
                     f'{frac(over, n)} \\\\')
        L += [r'\bottomrule', r'\end{tabular}']
        a.tex.write_text('\n'.join(L) + '\n')
        print('wrote', a.tex)


if __name__ == '__main__':
    main()
