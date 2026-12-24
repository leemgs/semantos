#!/usr/bin/env python3
"""Shared helpers for the R6 pre-registered runs of Semantos (#410).

Used by r6_sqlite_measure.py, r6_conflict_probe.py, r6_conflict_models.py,
r6_reliance_run.py.  No helper here invents or imputes a measurement: every
number is read from a committed JSON/JSONL record, a fresh local measurement,
or an API response's reported usage.

The running API spend ledger (results/r6-api-spend/ledger.json) is updated by
every hosted call from the provider-reported usage.cost; all R6 scripts refuse
to place a call that would take the total above the hard cap (8.00 USD).
"""
import hashlib
import json
import math
import random
import statistics
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = HERE / 'results'
LEDGER = RES / 'r6-api-spend' / 'ledger.json'
CAP_USD = 8.00
SEED = 20261225
BOOT_N = 10000

# Hosted models of the paper roster (six), OpenRouter slugs verified live on
# 2026-12-25 KST against https://openrouter.ai/api/v1/models pricing.
MODELS = [
    ('Llama-3.3-70B', 'meta-llama/llama-3.3-70b-instruct'),
    ('Qwen3-235B', 'qwen/qwen3-235b-a22b-2507'),
    ('DeepSeek-V3.2', 'deepseek/deepseek-v3.2'),
    ('Nemotron-3-Ultra-550B', 'nvidia/nemotron-3-ultra-550b-a55b'),
    ('Gemini-3.8-Flash', 'google/gemini-3.8-flash'),
    ('Gemini-3.1-Pro', 'google/gemini-3.1-pro-preview'),
]
SEEDS = [4088, 4089, 4090, 4091, 4092]
# The three models of the powered reliance run (plan section 4.4).
RELIANCE_MODELS = MODELS[:3]

# SQLite configurations, same names/order as domain_sqlite.py.
CONFIGS = {'sync_normal_delete': ('NORMAL', 'DELETE'), 'sync_normal_wal': ('NORMAL', 'WAL'),
           'sync_off_delete': ('OFF', 'DELETE'), 'sync_off_wal': ('OFF', 'WAL')}
ALLOWED = list(CONFIGS)


def sha256_text(text):
    return hashlib.sha256(text.encode()).hexdigest()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


# --------------------------------------------------------------------------- #
# Running API spend ledger
# --------------------------------------------------------------------------- #
def ledger_load(path=None):
    path = Path(path or LEDGER)
    if path.exists():
        return json.loads(path.read_text())
    return {'cap_usd': CAP_USD, 'total_cost_usd': 0.0, 'total_prompt_tokens': 0,
            'total_completion_tokens': 0, 'total_calls': 0, 'by_step': {}}


def ledger_add(step, meta, path=None, calls=1):
    """Add one API response's provider-reported usage to the running ledger."""
    path = Path(path or LEDGER)
    led = ledger_load(path)
    u = (meta or {}).get('usage') or {}
    cost = float(u.get('cost') or 0.0)
    led['total_cost_usd'] = round(led['total_cost_usd'] + cost, 6)
    led['total_prompt_tokens'] += int(u.get('prompt_tokens') or 0)
    led['total_completion_tokens'] += int(u.get('completion_tokens') or 0)
    led['total_calls'] += calls
    s = led['by_step'].setdefault(step, {'calls': 0, 'cost_usd': 0.0, 'prompt_tokens': 0, 'completion_tokens': 0})
    s['calls'] += calls
    s['cost_usd'] = round(s['cost_usd'] + cost, 6)
    s['prompt_tokens'] += int(u.get('prompt_tokens') or 0)
    s['completion_tokens'] += int(u.get('completion_tokens') or 0)
    led['updated_utc_ns'] = time.time_ns()
    ledger_path = path
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    ledger_path.write_text(json.dumps(led, indent=1) + '\n')
    return led


def budget_guard(step, projected_call_usd, path=None):
    """Stop cleanly before a call that could take the total beyond the hard cap."""
    led = ledger_load(path)
    if led['total_cost_usd'] + projected_call_usd > CAP_USD:
        raise SystemExit(
            f'BUDGET GUARD: total {led["total_cost_usd"]:.4f} + projected {projected_call_usd:.4f} '
            f'exceeds cap {CAP_USD:.2f} at {step}; stopping without the call')
    return led


# --------------------------------------------------------------------------- #
# OpenRouter call (same request shape as prompt_robustness.call)
# --------------------------------------------------------------------------- #
def call_openrouter(model, system, prompt, cap, seed, key, min_interval=1.0, last=None,
                    max_tokens=4096, temperature=0, opener=urllib.request.urlopen):
    """One OpenRouter chat-completions call with strict JSON schema (the audit's settings).

    Returns (content, meta).  HTTP/transport errors are retried with backoff;
    parse/validation errors are handled by the caller (same prompt, up to 3 attempts).
    """
    import model_audit
    last = last if last is not None else [0.0]
    context = json.loads(prompt)
    schema = model_audit.answer_schema(context['allowed_configs'], [e['id'] for e in context['evidence']])
    schema['properties']['cited_ids']['maxItems'] = cap
    payload = {'model': model, 'temperature': temperature, 'seed': seed, 'max_tokens': max_tokens,
               'messages': [{'role': 'system', 'content': system}, {'role': 'user', 'content': prompt}],
               'response_format': {'type': 'json_schema',
                                   'json_schema': {'name': 'selection', 'strict': True, 'schema': schema}},
               'provider': {'require_parameters': True}}
    attempts = []
    for attempt in range(7):
        time.sleep(max(0.0, last[0] + min_interval - time.monotonic()))
        last[0] = time.monotonic()
        req = urllib.request.Request(model_audit.PROVIDERS['openrouter'][0], data=json.dumps(payload).encode(),
                                     headers={'Content-Type': 'application/json', 'Authorization': 'Bearer ' + key})
        try:
            with opener(req, timeout=300) as resp:
                body = json.load(resp)
            if 'error' in body:
                raise RuntimeError(json.dumps(body['error'])[:300])
            break
        except (urllib.error.HTTPError, urllib.error.URLError, RuntimeError, TimeoutError) as exc:
            code = getattr(exc, 'code', None)
            attempts.append({'status': code, 'error': str(exc)[:300]})
            if code not in (None, 429, 500, 502, 503, 504) or attempt == 6:
                raise RuntimeError(f'failed after {len(attempts)} attempts: {attempts[-1]}')
            time.sleep(min(120, 10 * 2 ** attempt))
    choice = body['choices'][0]
    content = (choice['message'].get('content') or '').strip()
    if content.startswith('```') and content.endswith('```'):
        content = content.split('\n', 1)[1].rsplit('```', 1)[0]
    meta = {'reported_model': body.get('model'), 'response_id': body.get('id'),
            'routed_provider': body.get('provider'), 'finish_reason': choice.get('finish_reason'),
            'usage': body.get('usage'), 'retried_errors': attempts, 'utc_ns': time.time_ns()}
    return content, meta


def ask(model, system, prompt, allowed, ev, cap, seed, key, min_interval, last,
        attempts=3, step='r6', projected_usd=0.06, opener=urllib.request.urlopen):
    """Call, parse and schema-validate; up to `attempts` with the same prompt."""
    import model_audit
    out = {'status': 'invalid', 'attempts': 0, 'raw': None, 'meta': None, 'answer': None}
    for attempt in range(attempts):
        out['attempts'] += 1
        budget_guard(step, projected_usd)
        try:
            raw, meta = call_openrouter(model, system, prompt, cap, seed, key, min_interval, last, opener=opener)
        except Exception as exc:  # transport failure after the client's retries
            out['error'] = str(exc)[:300]
            continue
        ledger_add(step, meta)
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


# --------------------------------------------------------------------------- #
# Statistics
# --------------------------------------------------------------------------- #
def mean_t_ci(values, alpha=0.05):
    """Mean and two-sided Student-t interval over independent blocks."""
    from scipy import stats as st
    n = len(values)
    m = statistics.mean(values)
    sd = statistics.stdev(values) if n > 1 else 0.0
    hw = float(st.t.ppf(1 - alpha / 2, n - 1) * sd / math.sqrt(n)) if n > 1 else 0.0
    if sd == 0:
        p_one_sided = 0.0 if m > 0 else 1.0
    else:
        tstat = m / (sd / math.sqrt(n))
        p_one_sided = float(1 - st.t.cdf(tstat, n - 1))
    return {'n': n, 'mean': m, 'sd': sd, 'halfwidth': hw,
            'ci95': [m - hw, m + hw], 'one_sided_p_gt0': p_one_sided}


def bootstrap_mean_ci(values, n=BOOT_N, seed=SEED):
    """Percentile block bootstrap (two-sided 95% and one-sided 95% lower bound)."""
    rng = random.Random(seed)
    k = len(values)
    if k == 0:
        return {'ci95': [None, None], 'one_sided_lower95': None}
    means = []
    for _ in range(n):
        s = 0.0
        for _ in range(k):
            s += values[rng.randrange(k)]
        means.append(s / k)
    means.sort()
    return {'ci95': [means[int(0.025 * n)], means[int(0.975 * n)]],
            'one_sided_lower95': means[int(0.05 * n)]}


def exact_two_sided_mcnemar_p(a, b):
    """Exact two-sided McNemar p from the two discordant counts (a, b)."""
    m = a + b
    if m == 0:
        return 1.0
    k = min(a, b)
    tail = sum(math.comb(m, i) for i in range(k + 1)) / (2 ** m)
    return min(1.0, 2.0 * tail)


def holm(pvals):
    """Holm-Bonferroni adjusted p values (same order as input)."""
    m = len(pvals)
    order = sorted(range(m), key=lambda i: pvals[i])
    adj = [0.0] * m
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (m - rank) * pvals[i]))
        adj[i] = running
    return adj


def bh(pvals):
    """Benjamini-Hochberg q values (same order as input)."""
    m = len(pvals)
    order = sorted(range(m), key=lambda i: pvals[i])
    adj = [0.0] * m
    running = 1.0
    for rank in range(m - 1, -1, -1):
        i = order[rank]
        running = min(running, min(1.0, m * pvals[i] / (rank + 1)))
        adj[i] = running
    return adj


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return [None, None]
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [round(max(0.0, c - h), 4), round(min(1.0, c + h), 4)]
