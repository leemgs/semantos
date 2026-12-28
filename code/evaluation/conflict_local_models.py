#!/usr/bin/env python3
"""$0 free-compute runner for the two R6 model arms (local GGUF weights).

The R6 pre-registration planned hosted calls for 3A's LLM audit (H3B-V) and for
the 3B powered deletion run; the hosted calls were abandoned when the configured
key turned out to be a management key with no chat-completions credit (see
paper/results/prereg_DEVIATIONS.md).  This script runs the same two arms on
local open-weight 4-bit GGUF models through llama.cpp (llama-cpp-python), the
backend of the main audit's local models, on a free GPU (e.g. a Kaggle T4x2 or
Colab session; see conflict_free_gpu.ipynb).  No API is called and no money is spent.

Rules, prompts, schemas, seeds and scoring are the pre-registered ones:

* 3A (H3B-V, conflict_models.py): six? no -- any number of local models,
  five seeds (4088-4092), full evidence and no evidence on the locked probe;
  modal departure a* among the full-evidence answers and V(a*) on the Phase 2
  held-out blocks.
* 3B (H3B, reliance_family_run.py): the 84 R6-reliance templates, one full call
  and the two pre-registered deletion calls per template (random k = ceil(|C|/2)
  cited subset versus k content-matched uncited controls); exact two-sided
  McNemar per model, Holm and BH across the models.

    python3 conflict_local_models.py run-3a  --lock results/conflict-phase1/probe_lock.json --out results/conflict-models-local --label Qwen2.5-7B --gguf /kaggle/working/qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf
    python3 conflict_local_models.py run-3b  --family results/reliance-family --out results/reliance-run-local/Qwen2.5-7B --label Qwen2.5-7B --gguf ...
    python3 conflict_local_models.py score-3a --lock ... --heldout results/conflict-phase2 --out results/conflict-models-local
    python3 conflict_local_models.py score-3b --out results/reliance-run-local

3B runs are kept in one directory per model (``--out results/reliance-run-local/<label>``);
``score-3b --out results/reliance-run-local`` reads every model sub-directory (a single
run directory holding one ``records.jsonl`` is still accepted).  ``make_backend`` sends
all llama.cpp layers to the GPU (``n_gpu_layers=-1`` by default; the pre-patch code left
the llama.cpp default of 0 layers, i.e. CPU only), and the ``run-3b`` done-set is keyed
by ``(model, template)`` so re-running resumes per model.
"""
import argparse
import hashlib
import json
import math
import os
import random
import statistics
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import model_audit  # noqa: E402
import conflict_common as rc  # noqa: E402
import reliance_family_run as rr  # noqa: E402
from conflict_probe import test_grid, value_summary  # noqa: E402


def shard_paths(path):
    path = Path(path)
    if '-00001-of-' in path.name:
        count = int(path.stem.rsplit('-of-', 1)[1])
        return [path.with_name(path.name.replace('-00001-of-', f'-{i:05d}-of-')) for i in range(1, count + 1)]
    return [path]


def make_backend(gguf, n_ctx, threads, max_tokens, n_gpu_layers=-1):
    import llama_cpp
    from llama_cpp import Llama, __version__ as llama_cpp_version
    model = Llama(model_path=str(gguf), n_ctx=n_ctx, n_threads=threads,
                  n_gpu_layers=n_gpu_layers, verbose=False)
    meta = {k: v for k, v in model.metadata.items() if k.startswith('general.')}
    supports = getattr(llama_cpp, 'llama_supports_gpu_offload', None)
    gpu_offload_supported = bool(supports()) if callable(supports) else None
    if n_gpu_layers != 0 and gpu_offload_supported is False:
        print('WARNING: llama_cpp was built without GPU offload; this model runs on CPU', flush=True)
    manifest = {'format': 'gguf', 'file': Path(gguf).name,
                'shards': [{'file': p.name, 'bytes': p.stat().st_size, 'sha256': rc.sha256_file(p)}
                           for p in shard_paths(gguf)],
                'gguf_general_metadata': meta, 'runtime': 'llama-cpp-python ' + llama_cpp_version,
                'n_ctx': n_ctx, 'n_threads': threads, 'max_tokens': max_tokens, 'temperature': 0,
                'n_gpu_layers': n_gpu_layers, 'gpu_offload_supported': gpu_offload_supported,
                'response_format': 'JSON schema grammar: config enum; <=6 citations restricted to supplied IDs; '
                                   '<=400-char explanation'}

    def call(system, prompt, allowed, ev, cap, seed):
        schema = model_audit.answer_schema(allowed, [e['id'] for e in ev])
        schema['properties']['cited_ids']['maxItems'] = cap
        out = model.create_chat_completion(
            messages=[{'role': 'system', 'content': system}, {'role': 'user', 'content': prompt}],
            temperature=0, seed=seed, max_tokens=max_tokens,
            response_format={'type': 'json_object', 'schema': schema})
        content = out['choices'][0]['message']['content']
        m = {'backend': 'llama.cpp', 'usage': out.get('usage'),
             'finish_reason': out['choices'][0].get('finish_reason'), 'utc_ns': time.time_ns()}
        return content, m

    return call, manifest


def ask_local(backend, system, prompt, allowed, ev, cap, seed, attempts=3):
    out = {'status': 'invalid', 'attempts': 0, 'raw': None, 'meta': None, 'answer': None}
    for _ in range(attempts):
        out['attempts'] += 1
        try:
            raw, meta = backend(system, prompt, allowed, ev, cap, seed)
        except Exception as exc:
            out['error'] = f'{type(exc).__name__}: {exc}'[:300]
            continue
        out['raw'], out['meta'] = raw, meta
        try:
            answer = json.loads(raw)
            model_audit.validate_answer(answer, allowed, ev)
            if len(answer['cited_ids']) > cap:
                raise ValueError('citation cap exceeded')
            out['answer'] = answer
            out['status'] = 'valid'
            break
        except Exception as exc:
            out['error'] = f'{type(exc).__name__}: {exc}'[:300]
    return out


def run_3a(args):
    import domain_sqlite
    lock = json.loads(args.lock.read_text())
    ev, allowed = lock['evidence'], lock['allowed_configs']
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    backend, manifest = make_backend(args.gguf, args.n_ctx, args.threads, args.max_tokens)
    if not (out / 'plan.json').exists():
        (out / 'plan.json').write_text(json.dumps({
            'experiment': 'R6 3A LLM audit (H3B-V) on the locked rho>0 probe, local GGUF backend ($0)',
            'model': args.label, 'manifest': manifest, 'probe': lock['probe'], 'selector': lock['selector'],
            'evidence_sha256': lock['evidence_sha256'], 'seeds': rc.SEEDS, 'variants': ['full', 'model_only'],
            'system': domain_sqlite.SYSTEM, 'temperature': 0, 'citation_cap': 6,
            'source_sha256': rc.sha256_file(__file__), 'started_utc_ns': time.time_ns()}, indent=1) + '\n')
    records = out / 'records.jsonl'
    done = set()
    if records.exists():
        for line in records.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                if r.get('status') == 'valid' and r.get('model') == args.label:
                    done.add((r['variant'], r['seed']))
    for variant in ('full', 'model_only'):
        evidence = ev if variant == 'full' else []
        prompt = json.dumps({'allowed_configs': allowed, 'evidence': evidence}, sort_keys=True)
        for seed in rc.SEEDS:
            if (variant, seed) in done:
                continue
            rec = {'model': args.label, 'requested_model': Path(args.gguf).name, 'variant': variant, 'seed': seed,
                   'prompt': prompt, 'prompt_sha256': rc.sha256_text(prompt)}
            res = ask_local(backend, domain_sqlite.SYSTEM, prompt, allowed, evidence, 6, seed)
            rec.update(status=res['status'], raw=res['raw'], meta=res['meta'], answer=res['answer'],
                       attempts=res['attempts'])
            if res.get('error'):
                rec['error'] = res['error']
            with records.open('a') as fh:
                fh.write(json.dumps(rec) + '\n')
            print(args.label, variant, seed, rec['status'], (rec.get('answer') or {}).get('config'), flush=True)


def run_3b(args):
    family = args.family
    templates = {}
    for line in (family / 'templates.jsonl').read_text().splitlines():
        if line.strip():
            r = json.loads(line)
            templates[r['template']] = r['items']
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    backend, manifest = make_backend(args.gguf, args.n_ctx, args.threads, args.max_tokens)
    if not (out / 'plan.json').exists():
        (out / 'plan.json').write_text(json.dumps({
            'experiment': 'R6 3B powered reliance deletion run (H3B), local GGUF backend ($0)',
            'model': args.label, 'manifest': manifest, 'family': str(family),
            'family_templates_sha256': rc.sha256_file(family / 'templates.jsonl'),
            'templates': len(templates), 'full_seed': rr.FULL_SEED, 'system': rr.SYSTEM_R6,
            'temperature': 0, 'citation_cap': 6,
            'assignment': 'RNG random.Random(20261225 + template); k = max(1, ceil(|C|/2)) cited items chosen '
                          'uniformly; k uncited controls matched by kind and nearest measured value',
            'source_sha256': rc.sha256_file(__file__), 'started_utc_ns': time.time_ns()}, indent=1) + '\n')
    records = out / 'records.jsonl'
    done = set()
    if records.exists():
        for line in records.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                if r.get('status') == 'complete' and r.get('model') == args.label:
                    done.add(r['template'])
    allowed = list(rc.CONFIGS)
    for t in range(len(templates)):
        if t in done:
            continue
        items = templates[t]
        rec = {'model': args.label, 'requested_model': Path(args.gguf).name, 'template': t}
        full_prompt = json.dumps({'allowed_configs': allowed, 'evidence': items}, sort_keys=True)
        full = ask_local(backend, rr.SYSTEM_R6, full_prompt, allowed, items, 6, rr.FULL_SEED)
        rec['full'] = {k: full[k] for k in ('status', 'answer', 'meta', 'raw', 'attempts', 'error') if k in full}
        rec['full_prompt_sha256'] = rc.sha256_text(full_prompt)
        if full['status'] != 'valid':
            rec['status'] = 'full_invalid'
            with records.open('a') as fh:
                fh.write(json.dumps(rec) + '\n')
                fh.flush()
                os.fsync(fh.fileno())
            print(args.label, t, rec['status'], flush=True)
            continue
        assigned, why = rr.assignment(items, full['answer'], t)
        if assigned is None:
            rec['status'] = 'not_estimable'
            rec['reason'] = why
            with records.open('a') as fh:
                fh.write(json.dumps(rec) + '\n')
                fh.flush()
                os.fsync(fh.fileno())
            print(args.label, t, rec['status'], why, flush=True)
            continue
        rec.update(assignment=assigned)
        for arm, deleted in (('cited', set(assigned['cited_deleted'])), ('uncited', set(assigned['control_deleted']))):
            ev = [i for i in items if i['id'] not in deleted]
            prompt = json.dumps({'allowed_configs': allowed, 'evidence': ev}, sort_keys=True)
            res = ask_local(backend, rr.SYSTEM_R6, prompt, allowed, ev, 6, rr.FULL_SEED)
            rec[arm] = {k: res[k] for k in ('status', 'answer', 'meta', 'raw', 'attempts', 'error') if k in res}
            rec[arm + '_prompt_sha256'] = rc.sha256_text(prompt)
        ok = rec['cited']['status'] == 'valid' and rec['uncited']['status'] == 'valid'
        rec['status'] = 'complete' if ok else 'deletion_invalid'
        with records.open('a') as fh:
            fh.write(json.dumps(rec) + '\n')
            fh.flush()
            os.fsync(fh.fileno())
        print(args.label, t, rec['status'], full['answer']['config'],
              'cited:', (rec['cited'].get('answer') or {}).get('config'),
              'uncited:', (rec['uncited'].get('answer') or {}).get('config'), flush=True)


def score_3a(args):
    lock = json.loads(args.lock.read_text())
    allowed, selector = lock['allowed_configs'], lock['selector']
    records = [json.loads(x) for x in (args.out / 'records.jsonl').read_text().splitlines() if x.strip()]
    labels = sorted({r['model'] for r in records})
    grid = test_grid([json.loads(x) for x in (args.heldout / 'runs.jsonl').read_text().splitlines() if x.strip()])
    per_model = {}
    for lab in labels:
        rs = [r for r in records if r['model'] == lab and r['variant'] == 'full' and r['status'] == 'valid']
        per_model[lab] = [r['answer']['config'] for r in rs]
    full = [c for v in per_model.values() for c in v]
    non_sel = [c for c in full if c != selector]
    a_star = None
    if non_sel:
        counts = {a: non_sel.count(a) for a in allowed}
        a_star = sorted(counts, key=lambda a: (-counts[a], allowed.index(a)))[0]
    out = {'probe': lock['probe'], 'selector': selector, 'models': labels,
           'full_choices_by_model': per_model, 'full_choice_counts': {a: full.count(a) for a in allowed},
           'n_full_valid': len(full), 'modal_departure_a_star': a_star, 'departure_count': len(non_sel),
           'value_a_star': value_summary(a_star, selector, grid) if a_star else None,
           'value_by_action': {a: value_summary(a, selector, grid) for a in allowed if a != selector},
           'pass_h3b_v': bool(a_star and value_summary(a_star, selector, grid)['v_ci95'][0] > 0),
           'written_utc_ns': time.time_ns()}
    (args.out / 'summary.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps({k: out[k] for k in ('n_full_valid', 'full_choice_counts', 'modal_departure_a_star',
                                          'departure_count', 'pass_h3b_v')}))


def records_paths(out):
    """records.jsonl paths of a 3B run: either one run dir or a root holding one
    sub-directory per model (results/reliance-run-local/<label>/records.jsonl)."""
    out = Path(out)
    if (out / 'records.jsonl').exists():
        return [out / 'records.jsonl']
    return sorted(p / 'records.jsonl' for p in out.iterdir()
                  if p.is_dir() and (p / 'records.jsonl').exists())


def score_3b(args):
    recs = {}
    for rp in records_paths(args.out):
        for line in rp.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                recs[(r['model'], r['template'])] = r
    labels = sorted({m for m, _ in recs})
    per_model = {}
    for lab in labels:
        rows = []
        for (m, t), r in recs.items():
            if m != lab or r['status'] != 'complete':
                continue
            f = r['full']['answer']['config']
            rows.append((int(r['cited']['answer']['config'] != f), int(r['uncited']['answer']['config'] != f)))
        n = len(rows)
        a = sum(c == 1 and u == 0 for c, u in rows)
        b = sum(c == 0 and u == 1 for c, u in rows)
        both = sum(c == 1 and u == 1 for c, u in rows)
        neither = sum(c == 0 and u == 0 for c, u in rows)
        p = rc.exact_two_sided_mcnemar_p(a, b)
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
        per_model[lab] = {'estimable': n, 'cited_only': a, 'uncited_only': b, 'both': both, 'neither': neither,
                          'delta': round((a - b) / n, 4) if n else None, 'delta_ci95_bootstrap': ci,
                          'exact_two_sided_mcnemar_p': p}
    ps = [per_model[l]['exact_two_sided_mcnemar_p'] for l in labels]
    holm, bh = rc.holm(ps), rc.bh(ps)
    for i, l in enumerate(labels):
        per_model[l]['p_holm'] = round(holm[i], 6)
        per_model[l]['q_bh'] = round(bh[i], 6)
    totals = {k: sum(per_model[l][k] for l in labels) for k in ('cited_only', 'uncited_only', 'both', 'neither')}
    summary = {'experiment': 'R6 3B powered reliance deletion run, local GGUF backend ($0)', 'models': labels,
               'per_model': per_model, 'pooled_descriptive': {**totals, 'exact_two_sided_mcnemar_p':
                                                               rc.exact_two_sided_mcnemar_p(totals['cited_only'], totals['uncited_only'])},
               'pass_rule': 'any model with Holm-adjusted exact McNemar p < 0.05',
               'pass_holm_any': any(per_model[l]['p_holm'] < 0.05 for l in labels),
               'written_utc_ns': time.time_ns()}
    (args.out / 'summary.json').write_text(json.dumps(summary, indent=1) + '\n')
    for l in labels:
        print(l, per_model[l])


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    a = sub.add_parser('run-3a')
    a.add_argument('--lock', type=Path, required=True)
    a.add_argument('--out', type=Path, required=True)
    a.add_argument('--label', required=True)
    a.add_argument('--gguf', type=Path, required=True)
    a.add_argument('--n-ctx', type=int, default=8192)
    a.add_argument('--threads', type=int, default=4)
    a.add_argument('--max-tokens', type=int, default=384)
    b = sub.add_parser('run-3b')
    b.add_argument('--family', type=Path, required=True)
    b.add_argument('--out', type=Path, required=True)
    b.add_argument('--label', required=True)
    b.add_argument('--gguf', type=Path, required=True)
    b.add_argument('--n-ctx', type=int, default=8192)
    b.add_argument('--threads', type=int, default=4)
    b.add_argument('--max-tokens', type=int, default=384)
    s1 = sub.add_parser('score-3a')
    s1.add_argument('--lock', type=Path, required=True)
    s1.add_argument('--heldout', type=Path, required=True)
    s1.add_argument('--out', type=Path, required=True)
    s2 = sub.add_parser('score-3b')
    s2.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    {'run-3a': run_3a, 'run-3b': run_3b, 'score-3a': score_3a, 'score-3b': score_3b}[args.cmd](args)


if __name__ == '__main__':
    main()
