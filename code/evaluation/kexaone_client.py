#!/usr/bin/env python3
"""Minimal EXAONE API Platform client for the K-EXAONE 3A / 3B-pilot audits.

Frozen for the free-API K-EXAONE audits.  The key is read from the
environment variable EXAONE_API_KEY (vault named secret) only; it is never
printed, logged or written to any file.  Every HTTP attempt is appended to a
calls.jsonl ledger (no headers other than the remaining-quota counters).

v2 (2026-12-25): thread-safe request-start spacing (one global lock, >=1.2 s
between request starts) so independent calls can run concurrently with
staggered starts; no change to payload, seeds, schema or accounting.
"""
import json
import os
import threading
import time
import urllib.error
import urllib.request

URL = 'https://api.exaone.ai/v1/chat/completions'
MODEL = 'k-exaone'
DEFAULT_MIN_INTERVAL = 1.2  # seconds between request starts (limit: 1/s)

_START_LOCK = threading.Lock()
_LOG_LOCK = threading.Lock()
_LAST_START = [0.0]
_IN_FLIGHT = [0]


def _ledger_count(path):
    try:
        with open(path, 'r') as fh:
            return sum(1 for line in fh if line.strip())
    except FileNotFoundError:
        return 0


def _append(path, rec):
    with _LOG_LOCK:
        with open(path, 'a') as fh:
            fh.write(json.dumps(rec) + '\n')


class CallCapExceeded(RuntimeError):
    pass


def _acquire_slot(ledger_path, call_cap, min_interval):
    """Reserve one HTTP attempt; sleep until >= min_interval after the previous start."""
    with _START_LOCK:
        total = _ledger_count(ledger_path) + _IN_FLIGHT[0]
        if call_cap is not None and total >= call_cap:
            raise CallCapExceeded(f'call cap {call_cap} reached before the next request')
        wait = _LAST_START[0] + min_interval - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        _LAST_START[0] = time.monotonic()
        _IN_FLIGHT[0] += 1


def _release_slot():
    with _START_LOCK:
        _IN_FLIGHT[0] -= 1


def call_kexaone(system, prompt, schema, seed, *, ledger_path, step='', max_tokens=8192,
                 reasoning_effort='low', temperature=0.0, min_interval=DEFAULT_MIN_INTERVAL,
                 call_cap=None, timeout=600, max_http_attempts=3):
    """One chat-completions request (with 429/5xx retries, each logged).

    Returns (content, meta).  Raises CallCapExceeded before a request that would
    take the ledger past `call_cap` (counted in HTTP attempts).
    """
    key = os.environ.get('EXAONE_API_KEY')
    if not key:
        raise SystemExit('EXAONE_API_KEY is not set')
    payload = {
        'model': MODEL,
        'messages': [{'role': 'system', 'content': system},
                     {'role': 'user', 'content': prompt}],
        'temperature': temperature,
        'seed': seed,
        'max_tokens': max_tokens,
        'reasoning_effort': reasoning_effort,
        'stream': False,
        'response_format': {'type': 'json_schema',
                            'json_schema': {'name': 'selection', 'strict': True, 'schema': schema}},
    }
    body_bytes = json.dumps(payload).encode()
    last_err = None
    for attempt in range(max_http_attempts):
        _acquire_slot(ledger_path, call_cap, min_interval)
        status = None
        headers = {}
        raw_body = ''
        t0 = time.time()
        try:
            req = urllib.request.Request(URL, data=body_bytes, headers={
                'Content-Type': 'application/json', 'Authorization': 'Bearer ' + key})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                status = resp.status
                headers = {k.lower(): v for k, v in resp.headers.items()}
                raw_body = resp.read().decode('utf-8', 'replace')
        except urllib.error.HTTPError as exc:
            status = exc.code
            headers = {k.lower(): v for k, v in (exc.headers or {}).items()}
            try:
                raw_body = exc.read().decode('utf-8', 'replace')[:2000]
            except Exception:
                raw_body = ''
            last_err = f'HTTP {exc.code}: {raw_body[:300]}'
        except Exception as exc:  # URLError, TimeoutError, ...
            status = None
            last_err = f'{type(exc).__name__}: {exc}'[:300]
        dur = round(time.time() - t0, 3)
        entry = {'ts_utc_ns': time.time_ns(), 'step': step, 'seed': seed, 'http_status': status,
                 'duration_s': dur,
                 'x_day_rate_limit_remaining': headers.get('x-day-rate-limit-remaining'),
                 'x_minute_rate_limit_remaining': headers.get('x-minute-rate-limit-remaining'),
                 'x_second_rate_limit_remaining': headers.get('x-second-rate-limit-remaining')}
        try:
            if status == 200:
                try:
                    body = json.loads(raw_body)
                except Exception as exc:
                    entry['error'] = f'non-JSON 200 body: {exc}'[:300]
                    _append(ledger_path, entry)
                    last_err = entry['error']
                    continue
                choice = body['choices'][0]
                content = (choice['message'].get('content') or '')
                if content.startswith('\ufeff'):
                    content = content[1:]
                content = content.strip()
                meta = {'backend': 'exaone-api', 'requested_model': MODEL,
                        'reported_model': body.get('model'), 'response_id': body.get('id'),
                        'weight_version': (body.get('metadata') or {}).get('weight_version'),
                        'finish_reason': choice.get('finish_reason'), 'usage': body.get('usage'),
                        'reasoning_effort': reasoning_effort, 'max_tokens': max_tokens,
                        'temperature': temperature,
                        'x_day_rate_limit_remaining': headers.get('x-day-rate-limit-remaining'),
                        'utc_ns': time.time_ns()}
                entry.update({'http_status': 200, 'usage': body.get('usage'),
                              'finish_reason': choice.get('finish_reason'),
                              'response_id': body.get('id'), 'reported_model': body.get('model'),
                              'reasoning_chars': len(choice['message'].get('reasoning_content') or ''),
                              'content_chars': len(content)})
                _append(ledger_path, entry)
                return content, meta
            _append(ledger_path, {**entry, 'error': (last_err or '')[:300]})
            # retry only on rate-limit / server errors
            if status in (429, 500, 502, 503, 504) and attempt < max_http_attempts - 1:
                ra = headers.get('retry-after-ms') or headers.get('retry-after')
                try:
                    delay = (float(ra) / 1000.0) if headers.get('retry-after-ms') else float(ra)
                except Exception:
                    delay = 10.0 * (2 ** attempt)
                time.sleep(min(120.0, max(1.2, delay)))
                continue
            raise RuntimeError(f'K-EXAONE request failed: {last_err}')
        finally:
            _release_slot()
    raise RuntimeError(f'K-EXAONE request failed after retries: {last_err}')
