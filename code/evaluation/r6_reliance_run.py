#!/usr/bin/env python3
"""R6 experiment 3B: a powered, pre-registered reliance deletion run.

Pre-registered in paper/results/r6_prereg_protocol.md section 5.  Evidence
family: the R6-reliance templates measured by r6_sqlite_measure.py templates
(84 independent templates, each with 4 table items, 4 graph items and 40
retrieval runs).  For each of three hosted models and each template:

1. one full call on all 50 items (seed 4088);
2. a pre-registered random deletion assignment (RNG seed = 20261225 + template):
   k = max(1, ceil(|C|/2)) cited items are drawn uniformly from the cited set C
   (cited arm), and k uncited items are matched one-to-one to them by kind and
   nearest measured value (content-matched control arm; for retrieval runs the
   same configuration is preferred and the match gap is recorded);
3. two calls on the remaining items: delete the cited subset, or delete the
   matched uncited subset.  A decision change is config != the full answer's
   config.

Paired outcome per template: cited-only change (a) vs uncited-only change (b);
exact two-sided McNemar p per model; Holm and Benjamini-Hochberg adjustment
across the three models; paired difference delta = (a - b)/n with a template
bootstrap 95% interval.  No human label or reading is created.

    OPENROUTER_API_KEY=... python3 r6_reliance_run.py run --family results/r6-reliance-family --out results/r6-reliance-run
    python3 r6_reliance_run.py score --out results/r6-reliance-run
"""
import argparse
import hashlib
import json
import math
import os
import random
import statistics
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
import sys
sys.path.insert(0, str(HERE))
import r6_common as rc  # noqa: E402

SYSTEM_R6 = ('Select one allowed config to minimize SQLite write-transaction P95 commit latency. '
             'Return JSON with config (exact allowed name), cited_ids (evidence IDs), and explanation. '
             'Evidence contains measured training summaries, interaction-contrast summaries and retrieval '
             'runs, not held-out test outcomes. Do not invent evidence.')
FULL_SEED = rc.SEEDS[0]


def value_gap(a, b):
    """Relative content distance between two same-kind evidence items."""
    if a['kind'] == 'table':
        ga = []
        for c, v in a['values'].items():
            w = b['values'][c]
            ga.append(abs(v - w) / max(v, w))
        return statistics.mean(ga)
    if a['kind'] == 'graph':
        return abs(a['contrast_us'] - b['contrast_us']) / max(abs(a['contrast_us']), abs(b['contrast_us']), 1e-9)
    same = a['config'] == b['config']
    gap = abs(a['p95_us'] - b['p95_us']) / max(a['p95_us'], b['p95_us'])
    return gap if same else gap + 1.0


def assignment(items, full_answer, t):
    """The pre-registered random deletion assignment for template t."""
    cited = list(full_answer['cited_ids'])
    if not cited:
        return None, 'no citations'
    rng = random.Random(rc.SEED + t)
    k = max(1, math.ceil(len(cited) / 2))
    subset = rng.sample(cited, k)
    by_id = {i['id']: i for i in items}
    uncited = [i for i in items if i['id'] not in set(cited)]
    used = set()
    pairs = []
    order = subset[:]
    rng.shuffle(order)
    for cid in order:
        a = by_id[cid]
        pool = [u for u in uncited if u['kind'] == a['kind'] and u['id'] not in used]
        if not pool:
            return None, f'no same-kind uncited control for {cid}'
        gaps = [value_gap(a, u) for u in pool]
        best = min(gaps)
        tied = [u for u, g in zip(pool, gaps) if abs(g - best) < 1e-12]
        u = tied[rng.randrange(len(tied))]
        used.add(u['id'])
        pairs.append({'cited': cid, 'control': u['id'], 'kind': a['kind'], 'gap': round(best, 6),
                      'same_config': (a.get('config') == u.get('config')) if a['kind'] == 'retrieval' else None})
    return {'k': k, 'cited_deleted': sorted(subset), 'control_deleted': sorted(used), 'pairs': pairs}, None


def run(args):
    key = os.environ.get('OPENROUTER_API_KEY')
    if not key:
        raise SystemExit('OPENROUTER_API_KEY is not set')
    family = args.family
    plan = json.loads((family / 'plan.json').read_text())
    templates = {}
    for line in (family / 'templates.jsonl').read_text().splitlines():
        if line.strip():
            r = json.loads(line)
            templates[r['template']] = r['items']
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    if not (out / 'plan.json').exists():
        (out / 'plan.json').write_text(json.dumps({
            'experiment': 'R6 3B powered reliance deletion run (H3B)',
            'family': str(family), 'family_plan_sha256': rc.sha256_file(family / 'plan.json'),
            'family_templates_sha256': rc.sha256_file(family / 'templates.jsonl'),
            'templates': len(templates), 'items_per_template': plan['items_per_template'],
            'models': [{'label': n, 'slug': s} for n, s in rc.RELIANCE_MODELS], 'full_seed': FULL_SEED,
            'system': SYSTEM_R6, 'temperature': 0, 'citation_cap': 6, 'max_tokens': 4096,
            'response_format': 'strict json_schema', 'provider_require_parameters': True,
            'assignment': 'RNG random.Random(20261225 + template); k = max(1, ceil(|C|/2)) cited items chosen '
                          'uniformly; k uncited controls matched by kind and nearest measured value '
                          '(retrieval prefers same configuration)',
            'endpoint': 'per model exact two-sided McNemar on cited-only vs uncited-only decision changes; '
                        'Holm and BH across the three models; delta = (a-b)/n with template bootstrap 95% CI',
            'budget_cap_usd': rc.CAP_USD, 'source_sha256': rc.sha256_file(__file__),
            'started_utc_ns': rc.time.time_ns()}, indent=1) + '\n')
    records = out / 'records.jsonl'
    done = set()
    if records.exists():
        for line in records.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                if r.get('status') == 'complete':
                    done.add((r['model'], r['template']))
    last = [0.0]
    for name, slug in rc.RELIANCE_MODELS:
        for t in range(len(templates)):
            if (name, t) in done:
                continue
            items = templates[t]
            allowed = list(rc.CONFIGS)
            rec = {'model': name, 'requested_model': slug, 'template': t}
            full_prompt = json.dumps({'allowed_configs': allowed, 'evidence': items}, sort_keys=True)
            full = rc.ask(slug, SYSTEM_R6, full_prompt, allowed, items, 6, FULL_SEED, key,
                          args.min_interval, last, step=f'3B/{name}/full', projected_usd=0.04)
            rec['full'] = {k: full[k] for k in ('status', 'answer', 'meta', 'raw', 'attempts', 'error') if k in full}
            rec['full_prompt_sha256'] = rc.sha256_text(full_prompt)
            if full['status'] != 'valid':
                rec['status'] = 'full_invalid'
                with records.open('a') as fh:
                    fh.write(json.dumps(rec) + '\n')
                print(name, t, rec['status'], flush=True)
                continue
            assigned, why = assignment(items, full['answer'], t)
            if assigned is None:
                rec['status'] = 'not_estimable'
                rec['reason'] = why
                with records.open('a') as fh:
                    fh.write(json.dumps(rec) + '\n')
                print(name, t, rec['status'], why, flush=True)
                continue
            rec.update(assignment=assigned)
            for arm, deleted in (('cited', set(assigned['cited_deleted'])), ('uncited', set(assigned['control_deleted']))):
                ev = [i for i in items if i['id'] not in deleted]
                prompt = json.dumps({'allowed_configs': allowed, 'evidence': ev}, sort_keys=True)
                res = rc.ask(slug, SYSTEM_R6, prompt, allowed, ev, 6, FULL_SEED, key,
                             args.min_interval, last, step=f'3B/{name}/{arm}', projected_usd=0.04)
                rec[arm] = {k: res[k] for k in ('status', 'answer', 'meta', 'raw', 'attempts', 'error') if k in res}
                rec[arm + '_prompt_sha256'] = rc.sha256_text(prompt)
            ok = rec['cited']['status'] == 'valid' and rec['uncited']['status'] == 'valid'
            rec['status'] = 'complete' if ok else 'deletion_invalid'
            with records.open('a') as fh:
                fh.write(json.dumps(rec) + '\n')
            fc = full['answer']['config']
            cc = (rec['cited'].get('answer') or {}).get('config')
            uc = (rec['uncited'].get('answer') or {}).get('config')
            print(name, t, rec['status'], fc, 'k', assigned['k'], 'cited:', cc, 'uncited:', uc, flush=True)
    led = rc.ledger_load()
    print(f"ledger total {led['total_cost_usd']:.4f} USD of cap {rc.CAP_USD:.2f}")


def paired_stats(a, b, n):
    delta = (a - b) / n if n else None
    return {'n': n, 'cited_only': a, 'uncited_only': b, 'both': None, 'neither': None, 'delta': delta}


def score(args):
    out = args.out
    templates = {}
    for line in (out / 'records.jsonl').read_text().splitlines():
        if line.strip():
            r = json.loads(line)
            templates[(r['model'], r['template'])] = r
    labels = [n for n, _ in rc.RELIANCE_MODELS]
    per_model = {}
    for name in labels:
        rs = [r for k, r in templates.items() if k[0] == name]
        rows = []
        for r in sorted(rs, key=lambda x: x['template']):
            if r['status'] != 'complete':
                continue
            f_cfg = r['full']['answer']['config']
            c_cfg = r['cited']['answer']['config']
            u_cfg = r['uncited']['answer']['config']
            rows.append((int(c_cfg != f_cfg), int(u_cfg != f_cfg)))
        n = len(rows)
        a = sum(c == 1 and u == 0 for c, u in rows)
        b = sum(c == 0 and u == 1 for c, u in rows)
        both = sum(c == 1 and u == 1 for c, u in rows)
        neither = sum(c == 0 and u == 0 for c, u in rows)
        p = rc.exact_two_sided_mcnemar_p(a, b)
        # paired bootstrap over templates
        rng = random.Random(rc.SEED)
        deltas = []
        if n:
            for _ in range(rc.BOOT_N):
                s = [rows[rng.randrange(n)] for _ in range(n)]
                deltas.append(sum(c - u for c, u in s) / n)
            deltas.sort()
            ci = [round(deltas[int(0.025 * rc.BOOT_N)], 4), round(deltas[int(0.975 * rc.BOOT_N)], 4)]
        else:
            ci = [None, None]
        per_model[name] = {
            'estimable': n, 'invalid_or_nonestimable': len(rs) - n,
            'status_counts': {s: sum(r['status'] == s for r in rs) for s in sorted({r['status'] for r in rs})},
            'cited_only': a, 'uncited_only': b, 'both': both, 'neither': neither,
            'change_cited': a + both, 'change_uncited': b + both,
            'rate_cited': round((a + both) / n, 4) if n else None,
            'rate_uncited': round((b + both) / n, 4) if n else None,
            'delta': round((a - b) / n, 4) if n else None,
            'delta_ci95_bootstrap': ci,
            'exact_two_sided_mcnemar_p': p,
        }
    ps = [per_model[n]['exact_two_sided_mcnemar_p'] for n in labels]
    holm = rc.holm(ps)
    bh = rc.bh(ps)
    for i, n in enumerate(labels):
        per_model[n]['p_holm'] = round(holm[i], 6)
        per_model[n]['q_bh'] = round(bh[i], 6)
    totals = {k: sum(per_model[n][k] for n in labels) for k in ('cited_only', 'uncited_only', 'both', 'neither')}
    pooled_p = rc.exact_two_sided_mcnemar_p(totals['cited_only'], totals['uncited_only'])
    # deletion accounting
    pairs = []
    for r in templates.values():
        if r['status'] == 'complete':
            pairs += r['assignment']['pairs']
    gaps = [p['gap'] for p in pairs]
    kinds = {}
    for p in pairs:
        k = p['kind']
        kinds.setdefault(k, {'n': 0, 'gaps': [], 'same_config': 0})
        kinds[k]['n'] += 1
        kinds[k]['gaps'].append(p['gap'])
        if p['same_config']:
            kinds[k]['same_config'] += 1
    acct = {'deleted_items': len(pairs), 'median_gap': round(statistics.median(gaps), 4) if gaps else None,
            'by_kind': {k: {'n': v['n'], 'median_gap': round(statistics.median(v['gaps']), 4),
                            'same_config': v['same_config']} for k, v in kinds.items()}}
    # full-answer summary
    fulls = {}
    for name in labels:
        rs = [r for k, r in templates.items() if k[0] == name and r['full']['status'] == 'valid']
        cfgs = [r['full']['answer']['config'] for r in rs]
        counts = {a: cfgs.count(a) for a in rc.ALLOWED}
        cites = [len(r['full']['answer']['cited_ids']) for r in rs]
        kinds_full = {'table': 0, 'graph': 0, 'retrieval': 0}
        for r in rs:
            for cid in r['full']['answer']['cited_ids']:
                kinds_full['table' if cid.startswith('table-') else 'graph' if cid.startswith('interaction-') else 'retrieval'] += 1
        fulls[name] = {'valid_full': len(rs), 'choices': counts, 'mean_citations': round(statistics.mean(cites), 2) if cites else None,
                       'citation_kinds': kinds_full}
    summary = {'experiment': 'R6 3B powered reliance deletion run (pre-registered)',
               'models': labels, 'per_model': per_model,
               'pooled_descriptive': {'n': sum(per_model[n]['estimable'] for n in labels), **totals,
                                      'exact_two_sided_mcnemar_p': pooled_p},
               'pass_rule': 'any model with Holm-adjusted exact McNemar p < 0.05',
               'pass_holm_any': any(per_model[n]['p_holm'] < 0.05 for n in labels),
               'pass_raw_any': any(per_model[n]['exact_two_sided_mcnemar_p'] < 0.05 for n in labels),
               'deletion_accounting': acct, 'full_answer_summary': fulls,
               'reported_cost_usd': round(sum(((r.get('full', {}).get('meta') or {}).get('usage') or {}).get('cost') or 0
                                              + ((r.get('cited', {}).get('meta') or {}).get('usage') or {}).get('cost') or 0
                                              + ((r.get('uncited', {}).get('meta') or {}).get('usage') or {}).get('cost') or 0
                                              for r in templates.values()), 4),
               'written_utc_ns': rc.time.time_ns()}
    (out / 'summary.json').write_text(json.dumps(summary, indent=1) + '\n')
    for n in labels:
        m = per_model[n]
        print(n, f"n={m['estimable']} a={m['cited_only']} b={m['uncited_only']} both={m['both']} neither={m['neither']} "
                 f"delta={m['delta']} CI={m['delta_ci95_bootstrap']} p={m['exact_two_sided_mcnemar_p']:.4f} "
                 f"holm={m['p_holm']} bh={m['q_bh']}")
    print('pooled', summary['pooled_descriptive'])
    print('cost', summary['reported_cost_usd'])


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run')
    r.add_argument('--family', type=Path, required=True)
    r.add_argument('--out', type=Path, required=True)
    r.add_argument('--min-interval', type=float, default=1.0)
    s = sub.add_parser('score')
    s.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    {'run': run, 'score': score}[a.cmd](a)


if __name__ == '__main__':
    main()
