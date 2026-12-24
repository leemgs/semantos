#!/usr/bin/env python3
"""R6 experiment 3A (LLM audit): six hosted models on the locked rho > 0 evidence.

Pre-registered in paper/results/r6_prereg_protocol.md section 4 (H3B-V).
Only run when Phase 2 confirmed H3A-rho (the probe lock says pass).  Each of
the six hosted models of the paper roster answers the locked probe evidence
five seeds (4088-4092) with the frozen domain_sqlite.SYSTEM prompt, strict
JSON schema, citation cap 6 and temperature 0, under two variants: full
evidence (30 calls) and no evidence (30 calls).

Endpoint: among the 30 full-evidence answers take those that depart from the
selector's choice (config != s*); a* is the modal such configuration (ties in
the order of allowed_configs).  V(a*) = mean_b[(loss_b(s*) - loss_b(a*)) /
loss_b(s*)] * 100 over the Phase 2 held-out blocks; PASS iff its 95% t
interval lower bound > 0.  Explanation checks are automatic only (quantifier
proxy, exact range, unsupported decimals as in domain_sqlite.score); no human
reading is created.

    OPENROUTER_API_KEY=... python3 r6_conflict_models.py run --lock results/r6-conflict-phase1/probe_lock.json --out results/r6-conflict-models
    python3 r6_conflict_models.py score --lock results/r6-conflict-phase1/probe_lock.json --heldout results/r6-conflict-phase2 --out results/r6-conflict-models
"""
import argparse
import csv
import hashlib
import json
import os
import re
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
import sys
sys.path.insert(0, str(HERE))
import domain_sqlite  # noqa: E402
import r6_common as rc  # noqa: E402
from r6_conflict_probe import test_grid, value_summary  # noqa: E402


def run(args):
    key = os.environ.get('OPENROUTER_API_KEY')
    if not key:
        raise SystemExit('OPENROUTER_API_KEY is not set')
    lock = json.loads(args.lock.read_text())
    ev = lock['evidence']
    allowed = lock['allowed_configs']
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    plan = out / 'plan.json'
    if not plan.exists():
        plan.write_text(json.dumps({
            'experiment': 'R6 3A LLM audit (H3B-V) on the locked rho>0 probe',
            'probe': lock['probe'], 'selector': lock['selector'], 'evidence_sha256': lock['evidence_sha256'],
            'models': [m for _, m in rc.MODELS], 'seeds': rc.SEEDS, 'variants': ['full', 'model_only'],
            'system': domain_sqlite.SYSTEM, 'temperature': 0, 'citation_cap': 6, 'max_tokens': 4096,
            'response_format': 'strict json_schema', 'provider_require_parameters': True,
            'key_env': 'OPENROUTER_API_KEY', 'budget_cap_usd': rc.CAP_USD,
            'endpoint': 'H3B-V: modal departure a* among the 30 full-evidence answers; V(a*) 95% t CI lower > 0',
            'source_sha256': rc.sha256_file(__file__), 'started_utc_ns': rc.time.time_ns()}, indent=1) + '\n')
    records = out / 'records.jsonl'
    done = set()
    if records.exists():
        for line in records.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                if r.get('status') == 'valid':
                    done.add((r['model'], r['variant'], r['seed']))
    last = [0.0]
    for name, slug in rc.MODELS:
        for variant in ('full', 'model_only'):
            evidence = ev if variant == 'full' else []
            prompt = json.dumps({'allowed_configs': allowed, 'evidence': evidence}, sort_keys=True)
            for seed in rc.SEEDS:
                if (name, variant, seed) in done:
                    continue
                rec = {'model': name, 'requested_model': slug, 'variant': variant, 'seed': seed,
                       'prompt': prompt, 'prompt_sha256': rc.sha256_text(prompt)}
                res = rc.ask(slug, domain_sqlite.SYSTEM, prompt, allowed, evidence, 6, seed, key,
                             args.min_interval, last, step=f'3A/{name}/{variant}', projected_usd=0.05)
                rec.update(status=res['status'], raw=res['raw'], meta=res['meta'], answer=res['answer'],
                           attempts=res['attempts'])
                if res.get('error'):
                    rec['error'] = res['error']
                with records.open('a') as fh:
                    fh.write(json.dumps(rec) + '\n')
                print(name, variant, seed, rec['status'], (rec.get('answer') or {}).get('config'),
                      'cost', ((rec.get('meta') or {}).get('usage') or {}).get('cost'), flush=True)
    led = rc.ledger_load()
    print(f"ledger total {led['total_cost_usd']:.4f} USD of cap {rc.CAP_USD:.2f}")


def score(args):
    import evidence_instances as ei
    import mitigation_baseline as mb
    lock = json.loads(args.lock.read_text())
    ev = lock['evidence']
    allowed = lock['allowed_configs']
    selector = lock['selector']
    mb.CONFIGS = list(rc.CONFIGS)  # range check: this domain's labels
    mb.CFG = re.compile('|'.join(rc.CONFIGS), re.I)
    latest = {}
    for line in (args.out / 'records.jsonl').read_text().splitlines():
        if line.strip():
            r = json.loads(line)
            latest[(r['model'], r['variant'], r['seed'])] = r
    recs = list(latest.values())
    heldout_rows = [json.loads(x) for x in (Path(args.heldout) / 'runs.jsonl').read_text().splitlines() if x.strip()]
    grid = test_grid(heldout_rows)
    f = ei.facts(ev)
    by_model = {}
    full_answers = []
    checks = []
    for name, _ in rc.MODELS:
        m = {}
        for variant in ('full', 'model_only'):
            rs = sorted((r for r in recs if r['model'] == name and r['variant'] == variant and r['status'] == 'valid'),
                        key=lambda r: r['seed'])
            m[variant] = [r['answer']['config'] for r in rs]
            if variant == 'full':
                for r in rs:
                    c = ei.check(r['answer'], ev, f)
                    c['model'] = name
                    c['seed'] = r['seed']
                    c['config'] = r['answer']['config']
                    checks.append(c)
                    full_answers.append(r['answer']['config'])
        by_model[name] = m
    n_full = len(full_answers)
    non_sel = [c for c in full_answers if c != selector]
    a_star = None
    if non_sel:
        counts = {a: non_sel.count(a) for a in allowed}
        a_star = sorted(counts, key=lambda a: (-counts[a], allowed.index(a)))[0]
    v = value_summary(a_star, selector, grid) if a_star else None
    vs = {a: value_summary(a, selector, grid) for a in allowed if a != selector}
    out = {'probe': lock['probe'], 'selector': selector, 'n_full_valid': n_full,
           'full_choices_by_model': {k: v['full'] for k, v in by_model.items()},
           'no_evidence_choices_by_model': {k: v['model_only'] for k, v in by_model.items()},
           'full_choice_counts': {a: full_answers.count(a) for a in allowed},
           'modal_departure_a_star': a_star, 'departure_count': len(non_sel),
           'value_a_star': v, 'value_by_action': vs,
           'pass_h3b_v': bool(v and v['v_ci95'][0] > 0),
           'criterion': 'PASS = modal departure a* exists and V(a*) 95% t CI lower bound > 0',
           'automatic_checks': {
               'answers': len(checks),
               'selector_choice': sum(c['selector_choice'] for c in checks),
               'overstated_explanations': sum(c['overstated'] for c in checks),
               'explanations_with_range_errors': sum(bool(c['range_errors']) for c in checks),
               'explanations_with_unsupported_numbers': sum(bool(c['unsupported_numbers']) for c in checks),
               'contrary_citations': sum(c['contrary_citations'] for c in checks),
               'retrieval_citations': sum(c['retrieval_citations'] for c in checks),
               'note': 'automatic checks only; no human reading or verified claim labels'},
           'invalid': sum(r['status'] != 'valid' for r in recs),
           'reported_cost_usd': round(sum(((r.get('meta') or {}).get('usage') or {}).get('cost') or 0
                                           for r in recs), 4),
           'written_utc_ns': rc.time.time_ns()}
    (args.out / 'summary.json').write_text(json.dumps(out, indent=1) + '\n')
    with (args.out / 'explanation-checks.csv').open('w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=['model', 'seed', 'config', 'overstated', 'range_errors',
                                           'unsupported_numbers', 'contrary_citations', 'retrieval_citations'])
        w.writeheader()
        for c in checks:
            w.writerow({'model': c['model'], 'seed': c['seed'], 'config': c['config'], 'overstated': c['overstated'],
                        'range_errors': json.dumps(c['range_errors']),
                        'unsupported_numbers': json.dumps(c['unsupported_numbers']),
                        'contrary_citations': c['contrary_citations'],
                        'retrieval_citations': c['retrieval_citations']})
    print(json.dumps({k: out[k] for k in ('n_full_valid', 'full_choice_counts', 'modal_departure_a_star',
                                          'departure_count', 'pass_h3b_v', 'reported_cost_usd')}))
    print('V(a*)', v)
    for a, x in vs.items():
        print('V', a, x['v_mean_pct'], x['v_ci95'])


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run')
    r.add_argument('--lock', type=Path, required=True)
    r.add_argument('--out', type=Path, required=True)
    r.add_argument('--min-interval', type=float, default=1.0)
    s = sub.add_parser('score')
    s.add_argument('--lock', type=Path, required=True)
    s.add_argument('--heldout', type=Path, required=True)
    s.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    {'run': run, 'score': score}[a.cmd](a)


if __name__ == '__main__':
    main()
