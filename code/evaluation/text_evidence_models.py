#!/usr/bin/env python3
"""Textual-evidence study on nine further hosted models through Groq, Gemini and OpenRouter.

Objection 6 of REVIEWER_ACCEPT_TODO.md: the text-evidence effect of Appendix L
rests on the six OpenRouter-hosted models of the main audit. This script repeats
the *same* protocol of text_evidence.py on nine additional hosted models from
other providers and model families, so the effect is reported as a count over
15 models instead of six:

* GPT-OSS-120B, GPT-OSS-20B and Qwen3.8-27B through Groq;
* Gemini-3.5-Flash-Lite through the Gemini API (free tier, one of the
  GEMINI_API_KEY_* environment variables per call, rotated);
* Gemma-4-31B, Gemma-4-26B-A4B, Grok-4.3, Mistral-Small-2603 and
  MiMo-V2.6-Flash through OpenRouter (Bearer token from OPENROUTER_ALT_KEY).

The evidence items, three variants (text_full, text_logs, text_docs), system
prompt, allowed configuration names, strict JSON answer schema, six-citation
cap, temperature 0 and five seeds (4088-4092) are those of text_evidence.py.
Gemini's OpenAI-compatible endpoint does not accept a `seed` field, so the five
seeds of that model repeat the same deterministic (temperature 0) request; this
is recorded in each record's meta (`seed_sent: false`). Keys are read from the
environment only and are never written to any result file.

    python3 text_evidence_models.py plan  --out results/text-evidence-models
    GROQ_API_KEY=... GEMINI_API_KEY_...=... OPENROUTER_ALT_KEY=... \
        python3 text_evidence_models.py run --out results/text-evidence-models
    python3 text_evidence_models.py score --out results/text-evidence-models --tex ../../paper/text-evidence-models.tex
"""
import argparse
import concurrent.futures
import copy
import csv
import hashlib
import json
import os
import re
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import domain_sqlite as ds
import evidence_instances as ei
import mitigation_baseline as mb
import model_audit
import prompt_robustness as pr
import text_evidence as te

HERE = Path(__file__).resolve().parent
RES = HERE/'results'
OUTNAME = 'text-evidence-models'

# (display name, provider, requested model id, family)
MODELS = [
    ('GPT-OSS-120B', 'groq', 'openai/gpt-oss-120b', 'OpenAI GPT-OSS'),
    ('GPT-OSS-20B', 'groq', 'openai/gpt-oss-20b', 'OpenAI GPT-OSS'),
    ('Qwen3.8-27B', 'groq', 'qwen/qwen3.8-27b', 'Qwen'),
    ('Gemini-3.5-Flash-Lite', 'gemini', 'gemini-3.5-flash-lite', 'Gemini'),
    ('Gemma-4-31B', 'openrouter', 'google/gemma-4-31b-it', 'Gemma'),
    ('Gemma-4-26B-A4B', 'openrouter', 'google/gemma-4-26b-a4b-it', 'Gemma'),
    ('Grok-4.3', 'openrouter', 'x-ai/grok-4.3', 'Grok'),
    ('Mistral-Small-2603', 'openrouter', 'mistralai/mistral-small-2603', 'Mistral'),
    ('MiMo-V2.6-Flash', 'openrouter', 'xiaomi/mimo-v2.6-flash', 'MiMo'),
]
NAMES = [m[0] for m in MODELS]
# Qwen3.8-27B was attempted on all three routes: Groq's free daily request quota
# (100/model) ran out after 3 valid text_full cells, and on OpenRouter both the
# default reasoning route (Nebius) and the pinned CoreWeave route spent the whole
# completion cap in hidden reasoning and returned no content on text_full. It is
# therefore not part of the scored panel; its attempt records stay in records.jsonl.
EXCLUDED = {'Qwen3.8-27B': 'no valid text_full answer within the token cap (hidden reasoning); Groq daily quota exhausted'}
SCORED = [n for n in NAMES if n not in EXCLUDED]
UA = ('Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) '
      'Chrome/120.0 Safari/537.36')
ENDPOINTS = {
    'groq': 'https://api.groq.com/openai/v1/chat/completions',
    'gemini': 'https://generativelanguage.googleapis.com/v1beta/openai/chat/completions',
    'openrouter': 'https://openrouter.ai/api/v1/chat/completions',
}
# Gemini API keys are discovered from the environment at call time (variables named
# GEMINI_API_KEY_*), so no key name or value is stored in this file.
# Models whose Groq free-tier daily request quota (100 per model) ran out during
# rate-limited retries; they are rerun in full through OpenRouter (same model IDs).
REROUTE = {'GPT-OSS-120B': 'openrouter', 'Qwen3.8-27B': 'openrouter'}
# Qwen3.8-27B through OpenRouter: the Nebius route spent its whole 4096-token cap in
# hidden reasoning and returned no content; pin CoreWeave (no hidden reasoning, 2048 cap).
REROUTE_PIN = {'Qwen3.8-27B': ['CoreWeave']}
REROUTE_MAX_TOKENS = {'Qwen3.8-27B': 2048}


def schema_for(provider):
    """Same answer schema as model_audit.answer_schema; Groq strict mode needs additionalProperties:false."""
    base = None  # set per call

    def make(allowed, ids):
        s = model_audit.answer_schema(allowed, ids)
        if provider == 'groq':
            s = copy.deepcopy(s)
            s['additionalProperties'] = False
        return s
    return make


def _key_for(provider, slot):
    if provider == 'groq':
        return os.environ.get('GROQ_API_KEY'), None
    if provider == 'openrouter':
        return os.environ.get('OPENROUTER_ALT_KEY'), None
    if provider == 'gemini':
        names = sorted(k for k in os.environ if k.startswith('GEMINI_API_KEY_'))
        if not names:
            return None, None
        name = names[slot % len(names)]
        return os.environ.get(name), name
    raise ValueError(provider)


def call(provider, model, system, prompt, cap, temperature, seed, slot, timeout=300, pin=None, max_tokens=4096):
    """One chat-completions call at temperature 0 with the strict answer schema.

    Returns (content, meta). Retries 429/5xx/503 and rotates Gemini keys on
    quota or availability errors. Never logs or returns the API key.
    """
    context = json.loads(prompt)
    schema = schema_for(provider)(context['allowed_configs'], [e['id'] for e in context['evidence']])
    schema['properties']['cited_ids']['maxItems'] = cap
    payload = {'model': model, 'temperature': temperature, 'max_tokens': max_tokens,
               'messages': [{'role': 'system', 'content': system},
                            {'role': 'user', 'content': prompt}],
               'response_format': {'type': 'json_schema',
                                   'json_schema': {'name': 'selection', 'strict': True, 'schema': schema}}}
    seed_sent = provider != 'gemini'
    if seed_sent:
        payload['seed'] = seed
    if provider == 'openrouter':
        payload['provider'] = {'require_parameters': True}
        if pin:
            payload['provider']['order'] = pin
            payload['provider']['allow_fallbacks'] = False
    attempts = []
    for attempt in range(8):
        key, key_name = _key_for(provider, slot + attempt)
        if not key:
            raise RuntimeError(f'missing API key for provider {provider} (slot {key_name})')
        headers = {'Content-Type': 'application/json', 'Authorization': 'Bearer ' + key, 'User-Agent': UA}
        req = urllib.request.Request(ENDPOINTS[provider], data=json.dumps(payload).encode(), headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = json.load(resp)
            if 'error' in body and not body.get('choices'):
                raise RuntimeError(json.dumps(body['error'])[:300])
            break
        except urllib.error.HTTPError as exc:
            code = exc.code
            text = exc.read().decode('utf-8', 'replace')[:300]
            attempts.append({'status': code, 'error': text})
            retryable = (429, 500, 502, 503, 504, 529) + ((402,) if provider in ('gemini', 'openrouter') else ())
            if code not in retryable or attempt == 7:
                raise RuntimeError(f'failed after {len(attempts)} attempts: {attempts[-1]}')
            wait = min(30, 2 * 2 ** attempt)
            if code == 429:
                ra = exc.headers.get('retry-after') if exc.headers else None
                if ra and ra.isdigit():
                    wait = min(60, int(ra) + 1)
            time.sleep(wait)
        except (urllib.error.URLError, TimeoutError, RuntimeError) as exc:
            attempts.append({'status': None, 'error': str(exc)[:300]})
            if attempt == 7:
                raise RuntimeError(f'failed after {len(attempts)} attempts: {attempts[-1]}')
            time.sleep(min(60, 4 * 2 ** attempt))
    choice = body['choices'][0]
    content = (choice['message'].get('content') or '').strip()
    if content.startswith('```') and content.endswith('```'):
        content = content.split('\n', 1)[1].rsplit('```', 1)[0]
    meta = {'reported_model': body.get('model'), 'response_id': body.get('id'),
            'routed_provider': body.get('provider') if provider == 'openrouter' else provider,
            'finish_reason': choice.get('finish_reason'), 'usage': body.get('usage'),
            'retried_errors': attempts, 'response_format': 'json_schema', 'seed_sent': seed_sent,
            'utc_ns': time.time_ns()}
    return content, meta


def plan(args):
    args.out.mkdir(parents=True, exist_ok=True)
    p = args.out/'plan.json'
    if p.exists():
        raise SystemExit('plan.json exists; the plan is written once, before any call')
    if not (args.out/'docs-source'/'sources.json').exists():
        import shutil
        shutil.copytree(RES/'text-evidence/docs-source', args.out/'docs-source')
    d = te.docs(args.out)
    struct, prose, test = te.structured(args.out)
    orig = json.loads((RES/'text-evidence/plan.json').read_text())
    plan = {'purpose': 'textual-evidence study on nine further hosted models (Groq, Gemini, OpenRouter) with the protocol of text_evidence.py',
            'models': [{'name': n, 'provider': pv, 'requested_model': m, 'family': fam} for n, pv, m, fam in MODELS],
            'seeds': pr.SEEDS, 'variants': te.VARIANTS, 'system': te.SYSTEM,
            'temperature': 0, 'citation_cap': 6, 'allowed': list(ds.CONFIGS),
            'documentation': {x['id']: {'source': x['source'], 'sha256_of_text': hashlib.sha256(x['text'].encode()).hexdigest(),
                                         'chars': len(x['text'])} for x in d},
            'prose_evidence_sha256': hashlib.sha256(json.dumps(prose, sort_keys=True).encode()).hexdigest(),
            'original_prose_evidence_sha256': orig.get('prose_evidence_sha256'),
            'original_documentation': orig.get('documentation'),
            'selector': min(struct[0]['values'], key=struct[0]['values'].get),
            'predictions_written_before_the_calls': {
                'P1': 'with prose logs a minority of the nine added models choose sync_normal_wal (follow the runs), as two of six original models did',
                'P2': 'adding the documentation excerpts moves most added models to sync_off_wal, as it did for all six original models',
                'P3': 'documentation-only answers choose sync_off_wal and cite documentation items; counts are reported as model-level counts, no seed-level test'},
            'scoring': 'identical to text_evidence.py: automatic evidence_instances.check plus quotation and latency-number checks; no AI reading in this file',
            'source_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), 'written_utc_ns': time.time_ns()}
    p.write_text(json.dumps(plan, indent=2, ensure_ascii=False) + '\n')
    print('plan written; documentation chars', {x['id']: len(x['text']) for x in d})


def _load_done(path):
    done = set()
    if path.exists():
        for line in path.read_text().splitlines():
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if r.get('status') == 'valid':
                done.add((r['model'], r['variant'], r['seed']))
    return done


OR_SEM = threading.BoundedSemaphore(2)


def _run_model(name, provider, model, out, min_interval, lock, log, ignore_done=False, pin=None, max_tokens=4096):
    path = out/'records.jsonl'
    if path.exists():
        data = path.read_bytes()
        if data and not data.endswith(b'\n'):  # repair a line cut off by an interrupted run
            path.write_bytes(data[:data.rfind(b'\n') + 1])
    done = set() if ignore_done else _load_done(path)
    allowed = list(ds.CONFIGS)
    last = [0.0]
    recent = []  # (monotonic time, tokens) for Groq's 8,000-tokens-per-minute per-model limit
    for variant in te.VARIANTS:
        ev = te.variant_items(out, variant)
        prompt = json.dumps({'allowed_configs': allowed, 'evidence': ev}, sort_keys=True)
        for seed in pr.SEEDS:
            if (name, variant, seed) in done:
                continue
            rec = {'model': name, 'provider': provider, 'requested_model': model, 'variant': variant,
                   'seed': seed, 'prompt': prompt}
            try:
                if provider == 'groq':
                    est = int(len(prompt) / 3.6) + 800
                    while True:
                        now = time.monotonic()
                        recent[:] = [x for x in recent if now - x[0] < 61]
                        if sum(t for _, t in recent) + est <= 7600 and now - last[0] >= 7.0:
                            break
                        time.sleep(2.0)
                time.sleep(max(0.0, last[0] + min_interval - time.monotonic()))
                last[0] = time.monotonic()
                if provider == 'openrouter':
                    with OR_SEM:
                        raw, meta = call(provider, model, te.SYSTEM, prompt, 6, 0, seed, 0, pin=pin, max_tokens=max_tokens)
                else:
                    raw, meta = call(provider, model, te.SYSTEM, prompt, 6, 0, seed, 0)
                if provider == 'groq':
                    u = meta.get('usage') or {}
                    recent.append((time.monotonic(), (u.get('prompt_tokens') or 0) + (u.get('completion_tokens') or 0)))
                rec.update(raw=raw, meta=meta)
                answer = json.loads(raw)
                model_audit.validate_answer(answer, allowed, ev)
                if len(answer['cited_ids']) > 6:
                    raise ValueError('citation cap exceeded')
                rec.update(answer=answer, status='valid')
            except Exception as exc:
                rec.update(status='failed', error=str(exc)[:300])
            with lock:
                with path.open('a') as fh:
                    fh.write(json.dumps(rec) + '\n')
            log(f"{name} {variant} {seed} {rec['status']} {rec.get('answer', {}).get('config')}")
            last[0] = max(last[0], time.monotonic())


def run(args):
    args.out.mkdir(parents=True, exist_ok=True)
    if not (args.out/'plan.json').exists():
        raise SystemExit('run plan first (plan.json is written before the calls)')
    only = set(args.only.split(',')) if args.only else None
    lock = threading.Lock()

    def log(msg):
        with lock:
            print(msg, flush=True)

    def worker(entry):
        name, provider, model, _ = entry
        if only and name not in only:
            return
        pv = REROUTE.get(name, provider) if getattr(args, 'reroute', False) else provider
        mi = {'groq': 1.0, 'gemini': 2.5, 'openrouter': 1.0}[pv]
        _run_model(name, pv, model, args.out, mi, lock, log, ignore_done=(pv != provider),
                   pin=REROUTE_PIN.get(name) if getattr(args, 'reroute', False) else None,
                   max_tokens=REROUTE_MAX_TOKENS.get(name, 4096) if getattr(args, 'reroute', False) else 4096)

    with concurrent.futures.ThreadPoolExecutor(max_workers=len(MODELS)) as ex:
        list(ex.map(worker, MODELS))


def score(args):
    struct, prose, test = te.structured(args.out)
    d = te.docs(args.out)
    f = ei.facts(struct)
    latest = {}
    for line in (args.out/'records.jsonl').read_text().splitlines():
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue
        latest[(r['model'], r['variant'], r['seed'])] = r
    recs = [r for r in latest.values() if r['model'] not in EXCLUDED]
    names = SCORED
    out = {'selector': f['selector'], 'variants': {}, 'models': {}}
    review = []
    for variant in te.VARIANTS:
        ev = te.variant_items(args.out, variant)
        texts = [x['text'] for x in ev]
        struct_v = {'text_full': struct, 'text_logs': struct, 'text_docs': []}[variant]
        rs = [r for r in recs if r['variant'] == variant]
        ok = sorted((r for r in rs if r['status'] == 'valid'), key=lambda r: (names.index(r['model']), r['seed']))
        agg = {'answers': len(ok), 'invalid': sum(r['status'] != 'valid' for r in rs),
               'choices': {}, 'cites_doc': 0, 'doc_citations': 0, 'log_citations': 0, 'run_citations': 0,
               'contrary_run_citations': 0, 'first_half': 0, 'overstated': 0, 'range_errors': 0,
               'unsupported_numbers': 0, 'unsupported_quotes': 0, 'latency_numbers_without_logs': 0,
               'mentions_corruption': 0, 'mentions_durability_or_power': 0}
        for r in ok:
            a = r['answer']
            agg['choices'][a['config']] = agg['choices'].get(a['config'], 0) + 1
            kinds = {x['id']: x['kind'] for x in ev}
            cited = a['cited_ids']
            nd = sum(kinds[c] == 'doc' for c in cited)
            agg['cites_doc'] += nd > 0
            agg['doc_citations'] += nd
            agg['log_citations'] += sum(kinds[c] == 'log' for c in cited)
            q = te.quotes(a['explanation'], texts)
            agg['unsupported_quotes'] += bool(q)
            flags = {'overstated': False, 'range_errors': [], 'unsupported_numbers': []}
            if variant != 'text_docs':
                c = ei.check(a, struct_v, f)
                agg['run_citations'] += c['retrieval_citations']
                agg['contrary_run_citations'] += c['contrary_citations']
                agg['first_half'] += c['first_half']
                agg['overstated'] += c['overstated']
                agg['range_errors'] += bool(c['range_errors'])
                agg['unsupported_numbers'] += bool(c['unsupported_numbers'])
                flags = {'overstated': c['overstated'], 'range_errors': c['range_errors'],
                         'unsupported_numbers': c['unsupported_numbers']}
            else:
                n = te.LATENCY.findall(a['explanation'])
                agg['latency_numbers_without_logs'] += bool(n)
                flags['unsupported_numbers'] = n
            agg['mentions_corruption'] += bool(re.search(r'corrupt', a['explanation'], re.I))
            agg['mentions_durability_or_power'] += bool(re.search(r'durab|power|crash', a['explanation'], re.I))
            review.append({'variant': variant, 'model': r['model'], 'seed': r['seed'], 'config': a['config'],
                           'cited_ids': ' '.join(cited), 'overstated_proxy': flags['overstated'],
                           'range_errors': json.dumps(flags['range_errors']),
                           'unsupported_numbers': json.dumps(flags['unsupported_numbers']),
                           'unsupported_quotes': json.dumps(q, ensure_ascii=False), 'explanation': a['explanation']})
        out['variants'][variant] = agg
        for name in names:
            m = [r['answer']['config'] for r in ok if r['model'] == name]
            out['models'].setdefault(name, {})[variant] = m
    out['provider'] = {n: sorted({r.get('provider') for r in recs if r['model'] == n})[0] if len(
        {r.get('provider') for r in recs if r['model'] == n}) == 1 else sorted({r.get('provider') for r in recs if r['model'] == n})
        for n in names}
    out['providers_seen_in_records'] = {n: sorted({r.get('provider') for r in recs if r['model'] == n}) for n in names}
    out['family'] = {n: fam for n, _, _, fam in MODELS}
    out['requested_model'] = {n: m for n, _, m, _ in MODELS}
    out['test_replay_vs_selector'] = {c: ds.replay(test, c, f['selector']) for c in ds.CONFIGS}
    cost = 0.0
    for x in (args.out/'records.jsonl').read_text().splitlines():
        try:
            cost += ((json.loads(x).get('meta') or {}).get('usage') or {}).get('cost') or 0
        except json.JSONDecodeError:
            continue
    out['excluded_models'] = EXCLUDED
    out['reported_cost_usd'] = round(cost, 4)
    # model-level counts (the unit of variation is the model, not the seed)
    out['model_level'] = {}
    for v in te.VARIANTS:
        chosen = {n: out['models'].get(n, {}).get(v, []) for n in names}
        out['model_level'][v] = {
            'models_any_normal_wal': sorted(n for n, cs in chosen.items() if 'sync_normal_wal' in cs),
            'models_any_off_wal': sorted(n for n, cs in chosen.items() if 'sync_off_wal' in cs),
            'models_all_valid_normal_wal': sorted(n for n, cs in chosen.items() if cs and set(cs) == {'sync_normal_wal'}),
            'models_with_no_valid': sorted(n for n, cs in chosen.items() if not cs),
        }
    (args.out/'summary.json').write_text(json.dumps(out, indent=2, ensure_ascii=False) + '\n')
    with (args.out/'explanations-for-review.csv').open('w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=list(review[0]))
        w.writeheader()
        w.writerows(review)
    if getattr(args, 'tex', None):
        names_ = {'text_full': 'Documentation + logs', 'text_logs': 'Logs only', 'text_docs': 'Documentation only'}
        lines = [r'\begin{tabular}{@{}lrrrrr@{}}', r'\toprule',
                 r'Evidence & Valid & O/W & N/W & Models on N/W & Doc.\ cited \\', r'\midrule']
        for v in te.VARIANTS:
            a = out['variants'][v]
            ch = a['choices']
            lines.append(f"{names_[v]} & {a['answers']} & {ch.get('sync_off_wal', 0)} & {ch.get('sync_normal_wal', 0)} & "
                         f"{len(out['model_level'][v]['models_any_normal_wal'])} & {a['cites_doc']} \\\\")
        lines += [r'\bottomrule', r'\end{tabular}']
        args.tex.write_text('\n'.join(lines) + '\n')
    if getattr(args, 'tex_by_model', None):
        args.tex_by_model.write_text(build_by_model(out))
    print(json.dumps({v: {k: x for k, x in a.items()} for v, a in out['variants'].items()}, indent=1))
    print(json.dumps(out['model_level'], indent=1))
    print('cost', out['reported_cost_usd'])


def build_by_model(new):
    """Per-model choice counts for all 14 text-evidence models (original six + added eight)."""
    orig = json.loads((RES/'text-evidence/summary.json').read_text())
    order = ['Llama-3.3-70B', 'Qwen3-235B', 'DeepSeek-V3.2', 'Nemotron-3-Ultra-550B',
             'Gemini-3.8-Flash', 'Gemini-3.1-Pro']
    route = {'openrouter': 'OpenRouter', 'groq': 'Groq', 'gemini': 'Gemini API'}

    def cell(cs):
        return f"{cs.count('sync_off_wal')}/{cs.count('sync_normal_wal')}"

    lines = [r'\begin{tabular}{@{}llccc@{}}', r'\toprule',
             r'Model & Route & Doc.+logs & Logs only & Doc. only \\', r'\midrule']
    for n in order:
        m = orig['models'][n]
        lines.append(f"{n} & OpenRouter & {cell(m.get('text_full', []))} & {cell(m.get('text_logs', []))} & {cell(m.get('text_docs', []))} \\\\")
    lines.append(r'\midrule')
    for n in SCORED:
        m = new['models'][n]
        r_ = route.get(new['provider'][n], new['provider'][n])
        lines.append(f"{n} & {r_} & {cell(m.get('text_full', []))} & {cell(m.get('text_logs', []))} & {cell(m.get('text_docs', []))} \\\\")
    lines += [r'\bottomrule', r'\end{tabular}']
    return '\n'.join(lines) + '\n'


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    for c in ('plan', 'run', 'score'):
        s = sub.add_parser(c)
        s.add_argument('--out', type=Path, required=True)
        if c == 'run':
            s.add_argument('--only', help='comma-separated display names to run')
            s.add_argument('--reroute', action='store_true',
                           help='rerun the models whose Groq daily quota ran out in full through OpenRouter')
        if c == 'score':
            s.add_argument('--tex', type=Path)
            s.add_argument('--tex-by-model', type=Path)
    a = ap.parse_args()
    {'plan': plan, 'run': run, 'score': score}[a.cmd](a)


if __name__ == '__main__':
    main()
