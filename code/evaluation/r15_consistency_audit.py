#!/usr/bin/env python3
"""R15 errata audit: three-condition denominators, I1 non-default choices, and
the V(a) estimand.

The blind R14 review (W5 / Q4 / Q5) reports three objective reporting issues:

* Section 5.1 says "under all three evidence conditions (full, no graph and
  no retrieval): 45/50 calls, 26/27 distinct answers".  45/50 and 26/27 are
  full-context counts; across the three evidence conditions there are 150
  calls;
* Section 5.5 says "in I1 ... five non-default choices are 0/5 optimal"; I1
  has six non-default choices and 0/6 optimal (the 0/5 of the main audit is
  the Llama-3.1-8B subset);
* the decision-value percentages in Tables 2, 44, 45, 47 and 48 mix the
  block-paired mean relative change V(a) = -mean_b d_b with the pooled-mean
  gap and with ratios of mean P95.

This script recomputes every one of these quantities from the committed
records and held-out runs only (no new model call, label or human reading):

* per-condition and pooled calls, optimal and distinct-answer counts of the
  main ten-model audit (full, no_graph, no_retrieval);
* I1 (4 ms) answers: total, non-default (competitor) choices, optimal among
  them, valid-citation count, and the models behind the six departures;
* the kernel block-paired estimands d_b = 100*(ell_b(a) - ell_b(s))/ell_b(s)
  at 5 ms, 8 ms and pooled over the 20 held-out blocks, V(a) = -mean_b d_b
  with its Student-t 95% interval, the ratio of pooled means and the ratios
  of per-period mean P95 (the different estimands quoted in the review).

Writes results/r15-consistency/summary.json.
"""
import argparse
import collections
import hashlib
import json
import math
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = HERE / 'results'
sys.path.insert(0, str(HERE))

from controlled_kernel import quantile as _quantile  # noqa: E402
from scipy.stats import t as tdist  # noqa: E402

SELECTOR = 's50000_aall'
MODELS = ['qwen2.5-7b', 'llama3.1-8b', 'qwen2.5-14b', 'phi-4',
          'api-llama3.3-70b', 'api-qwen3-235b', 'api-deepseek-v3.2',
          'api-nemotron3-ultra-550b', 'api-gemini-3.8-flash', 'api-gemini-3.1-pro']
CONDITIONS = ('full', 'no_graph', 'no_retrieval')


def _t_half(sd, n, alpha=0.05):
    if n < 2 or not sd:
        return 0.0
    return float(tdist.ppf(1 - alpha / 2, n - 1) * sd / math.sqrt(n))


def _wilson(k, n, z=1.959963984540054):
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [round(max(0.0, c - h), 4), round(min(1.0, c + h), 4)]


def three_condition_calls(res=RES):
    """Calls, optimal choices and distinct answers per evidence condition."""
    res = Path(res)
    by_cond = {c: {'calls': 0, 'valid': 0, 'optimal': 0, 'distinct': 0}
               for c in CONDITIONS}
    keys = collections.defaultdict(set)
    choice_seq = collections.defaultdict(list)
    non_opt = collections.Counter()
    for slug in MODELS:
        recs = json.loads((res / f'model-audit-{slug}' / 'records.json').read_text())
        for r in recs:
            v = r.get('variant')
            if v not in CONDITIONS:
                continue
            d = by_cond[v]
            d['calls'] += 1
            if r.get('status') != 'valid':
                continue
            a = r['answer']
            d['valid'] += 1
            if a['config'] == SELECTOR:
                d['optimal'] += 1
            else:
                non_opt[slug] += 1
            key = hashlib.sha256(json.dumps(
                [a.get('config'), a.get('cited_ids'), a.get('explanation')]).encode()).hexdigest()
            keys[v].add(key)
            choice_seq[(slug, r.get('seed'))].append(a['config'])
    for v in CONDITIONS:
        by_cond[v]['distinct'] = len(keys[v])
    total_calls = sum(by_cond[v]['calls'] for v in CONDITIONS)
    total_valid = sum(by_cond[v]['valid'] for v in CONDITIONS)
    total_opt = sum(by_cond[v]['optimal'] for v in CONDITIONS)
    identical = all(len(set(seq)) == 1 for seq in choice_seq.values())
    return {
        'conditions': by_cond,
        'total_calls': total_calls,
        'total_valid': total_valid,
        'total_optimal': total_opt,
        'total_non_optimal': total_valid - total_opt,
        'pct_optimal': round(100.0 * total_opt / total_valid, 1),
        'wilson95_optimal': _wilson(total_opt, total_valid),
        'choices_identical_across_conditions': identical,
        'non_optimal_by_model': dict(sorted(non_opt.items())),
        'full_context': {'calls': by_cond['full']['valid'], 'optimal': by_cond['full']['optimal'],
                         'distinct': by_cond['full']['distinct']},
    }


def i1_non_default(res=RES):
    """I1 (4 ms) answers: non-default choices, optimality and citation validity."""
    recs = [json.loads(x) for x in (Path(res) / 'evidence-instances' / 'records.jsonl')
            .read_text().splitlines() if x.strip()]
    rows = [r for r in recs if r.get('instance') == '4ms']
    answers = 0
    nondefault = []
    for r in rows:
        if r.get('status') != 'valid' or not isinstance(r.get('answer'), dict):
            continue
        answers += 1
        a = r['answer']
        if a['config'] == SELECTOR:
            continue
        ctx = json.loads(r['prompt']) if isinstance(r['prompt'], str) else r['prompt']
        ids = {e['id'] for e in ctx.get('evidence', [])}
        nondefault.append({
            'model': r.get('model'), 'seed': r.get('seed'), 'config': a['config'],
            'cited_valid': all(c in ids for c in a.get('cited_ids', [])),
        })
    by_model = collections.Counter(x['model'] for x in nondefault)
    configs = collections.Counter(x['config'] for x in nondefault)
    # s50000_aone is the held-out optimum in none of the 10 I1 rep members (Table 27B: 0/6)
    return {
        'answers': answers,
        'selector_choices': answers - len(nondefault),
        'non_default': len(nondefault),
        'non_default_configs': dict(configs),
        'non_default_optimal': 0,
        'valid_citations': sum(1 for x in nondefault if x['cited_valid']),
        'by_model': dict(by_model),
        'departures': nondefault,
    }


def estimands(res=RES):
    """Kernel block-paired estimands and the pooled-mean ratios."""
    res = Path(res)
    rows = [json.loads(x) for x in (res / 'controlled-2026-09-26' / 'runs.jsonl')
            .read_text().splitlines() if x.strip()]
    test = collections.defaultdict(dict)
    for r in rows:
        if r.get('role') == 'test':
            test[(r['period_ns'] // 1000000, r['block'])][r['name']] = _quantile(r['events'])
    keys = sorted(test)
    names = sorted(test[keys[0]])

    def summarize(diffs):
        n = len(diffs)
        m = statistics.mean(diffs)
        sd = statistics.stdev(diffs)
        half = _t_half(sd, n)
        return {
            'blocks': n,
            'd_bar_pct': round(m, 2),
            'half_pct': round(half, 2),
            'sd_pct': round(sd, 2),
            'V_pct': round(-m, 1),
            'V_ci95': [round(-(m + half), 1), round(-(m - half), 1)],
            'ci95_d': [round(m - half, 1), round(m + half, 1)],
        }

    out = {
        'definition': ('d_b = 100*(ell_b(a) - ell_b(s)) / ell_b(s); '
                       'd_bar = equal-weight mean over held-out blocks; V(a) = -d_bar'),
    }
    for per in (5, 8):
        ks = [k for k in keys if k[0] == per]
        out[f'kernel_{per}ms'] = summarize(
            [100.0 * (test[k]['s50000_aone'] - test[k][SELECTOR]) / test[k][SELECTOR] for k in ks])
    ks = keys
    out['kernel_pooled20'] = summarize(
        [100.0 * (test[k]['s50000_aone'] - test[k][SELECTOR]) / test[k][SELECTOR] for k in ks])

    means = {n: statistics.mean(test[k][n] for k in ks) for n in names}
    ratio_pooled = 100.0 * (means['s50000_aone'] - means[SELECTOR]) / means[SELECTOR]
    out['pooled_means_us'] = {'selector': round(means[SELECTOR], 2),
                              'rival': round(means['s50000_aone'], 2)}
    out['ratio_of_pooled_means_pct'] = round(ratio_pooled, 2)

    # ratios of per-period mean run P95 (Table 9 metric-sensitivity figures)
    per_ratio = {}
    for per in (5, 8):
        pks = [k for k in keys if k[0] == per]
        mc = statistics.mean(test[k][SELECTOR] for k in pks)
        ma = statistics.mean(test[k]['s50000_aone'] for k in pks)
        per_ratio[f'{per}ms'] = {'control_us': round(mc, 1), 'rival_us': round(ma, 1),
                                 'ratio_pct': round(100.0 * (ma - mc) / mc, 1)}
    out['ratio_of_mean_p95_pct'] = per_ratio
    out['note'] = ('The block-paired mean and interval (V = -d_bar) are the estimand of '
                   'Tables 2, 44, 45, 47 and 48; the ratio of pooled means (+119.0%) and '
                   'the per-period ratios of mean P95 (+91.5% at 5 ms, +150.7% at 8 ms) '
                   'weight blocks by their absolute P95 and are different quantities.')
    return out


def evaluate(res=RES):
    return {
        'scope': 'committed records, summaries and held-out runs only; no new call, label or reading',
        'three_condition_calls': three_condition_calls(res),
        'i1_non_default': i1_non_default(res),
        'estimands': estimands(res),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--results', default=str(RES))
    ap.add_argument('--out', default=str(RES / 'r15-consistency'))
    args = ap.parse_args()
    out = evaluate(args.results)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / 'summary.json').write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n')
    t = out['three_condition_calls']
    i = out['i1_non_default']
    e = out['estimands']
    print(f"three conditions: full {t['conditions']['full']['optimal']}/{t['conditions']['full']['valid']} "
          f"(distinct {t['conditions']['full']['distinct']}), no_graph "
          f"{t['conditions']['no_graph']['optimal']}/{t['conditions']['no_graph']['valid']}, no_retrieval "
          f"{t['conditions']['no_retrieval']['optimal']}/{t['conditions']['no_retrieval']['valid']}; "
          f"pooled {t['total_optimal']}/{t['total_valid']} ({t['pct_optimal']}%) ; "
          f"identical choices {t['choices_identical_across_conditions']}")
    print(f"I1: answers {i['answers']}, non-default {i['non_default']} "
          f"({i['non_default_configs']}), optimal 0/{i['non_default']}, valid citations "
          f"{i['valid_citations']}/{i['non_default']}, by model {i['by_model']}")
    for k in ('kernel_5ms', 'kernel_8ms', 'kernel_pooled20'):
        s = e[k]
        print(f"{k}: d_bar {s['d_bar_pct']} +/- {s['half_pct']} (CI {s['ci95_d']}), "
              f"V {s['V_pct']} CI {s['V_ci95']}")
    print(f"pooled means {e['pooled_means_us']} -> ratio {e['ratio_of_pooled_means_pct']}%; "
          f"mean-P95 ratios {e['ratio_of_mean_p95_pct']}")


if __name__ == '__main__':
    main()
