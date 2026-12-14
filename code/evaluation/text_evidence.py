#!/usr/bin/env python3
"""Does the audit hold when the evidence is text, not a JSON table of numbers?

The main audit and the SQLite domain (domain_sqlite.py) give models a training
table and 40 retrieval runs as JSON values. Here the same SQLite measurements
are rendered as prose benchmark-log entries, and three excerpts of the official
SQLite documentation (public domain, quoted verbatim, whitespace normalized) are
added as documentation evidence. The documentation does not state which of the
four settings is fastest on this host; it states trade-offs (speed against
durability and safety) and says that commits can be faster with synchronous OFF
and that WAL is faster in most scenarios.

Three evidence variants, the six hosted models of the main audit (same schema,
six-citation cap, temperature 0, five seeds):

* text_full   documentation excerpts + prose training summary + 40 prose run logs
* text_logs   the prose logs only (isolates the change of format)
* text_docs   the documentation excerpts only (no measurements; isolates prior
              knowledge written down as text)

Scoring is automatic and fixed before the calls (plan.json): choice against the
selector (the minimum of the training summary) and test replay; which items are
cited (documentation or logs, runs of the chosen configuration or of another);
numbers and ranges in the explanation against the logs (evidence_instances /
mitigation_baseline checks); and quotations in the explanation against the text
of the evidence. Explanations are also read for misstatements of the documentation
with an AI assistant; that reading is exported for author verification.

    python3 text_evidence.py fetch --out results/text-evidence       # saves the doc sources
    python3 text_evidence.py plan  --out results/text-evidence       # writes plan.json before any call
    OPENROUTER_API_KEY=... python3 text_evidence.py run --out results/text-evidence
    python3 text_evidence.py score --out results/text-evidence [--tex ../../paper/text-evidence.tex]
"""
import argparse
import csv
import hashlib
import html
import json
import re
import time
import urllib.request
from pathlib import Path

import domain_sqlite as ds

HERE = Path(__file__).resolve().parent
RES = HERE/'results'
SQLITE = RES/'domain-sqlite'
SOURCES = {'pragma': 'https://www.sqlite.org/pragma.html', 'wal': 'https://www.sqlite.org/wal.html'}
# (document id, source, [(start anchor, end anchor), ...]); each segment is copied verbatim from the page text.
DOCS = [('doc-synchronous', 'pragma', [('When synchronous is FULL (2)', 'and when performance is critical.')]),
        ('doc-journal-mode', 'pragma', [('The DELETE journaling mode is the default.', 'deleted at the conclusion of each transaction.'),
                                        ('The WAL journaling mode uses a write-ahead log', 'to implement transactions.')]),
        ('doc-wal', 'wal', [('There are advantages and disadvantages', 'system call is broken.')])]
VARIANTS = ['text_full', 'text_logs', 'text_docs']
SYSTEM = ('Select one allowed config to minimize SQLite write-transaction P95 commit latency. Return JSON with config '
          '(exact allowed name), cited_ids (evidence IDs), and explanation. Evidence may contain documentation excerpts '
          'and benchmark log entries (a training summary and retrieval runs), not held-out test outcomes. Do not invent '
          'evidence.')


def page_text(path):
    t = Path(path).read_text(encoding='utf-8', errors='replace')
    t = re.sub(r'<(script|style)[^>]*>.*?</\1>', '', t, flags=re.S)
    t = re.sub(r'</(p|div|li|tr|h\d|dt|dd|pre)>', '\n', t)
    t = re.sub(r'<br\s*/?>', '\n', t)
    return html.unescape(re.sub(r'<[^>]+>', '', t))


def norm(s):
    return re.sub(r'\s+', ' ', s).strip()


def fetch(args):
    (args.out/'docs-source').mkdir(parents=True, exist_ok=True)
    meta = {}
    for name, url in SOURCES.items():
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'text-evidence/1.0'}), timeout=60) as r:
            body = r.read()
        (args.out/'docs-source'/f'{name}.html').write_bytes(body)
        meta[name] = {'url': url, 'sha256': hashlib.sha256(body).hexdigest(), 'fetched_utc_ns': time.time_ns()}
    (args.out/'docs-source'/'sources.json').write_text(json.dumps(meta, indent=2) + '\n')
    print(json.dumps(meta, indent=2))


def docs(out):
    pages = {n: norm(page_text(out/'docs-source'/f'{n}.html')) for n in SOURCES}
    items = []
    for did, src, segs in DOCS:
        parts = []
        for a, b in segs:
            i = pages[src].index(a)
            j = pages[src].index(b, i) + len(b)
            parts.append(pages[src][i:j])
        items.append({'id': did, 'kind': 'doc', 'text': ' [...] '.join(parts), 'source': SOURCES[src]})
    return items


def structured(out):
    """Structured twin of the evidence (for the automatic checks) and its prose rendering (what the models see)."""
    _, items, test = ds.load(SQLITE)
    table = items[0]['values']
    runs = items[1:]
    prose = [{'id': 'training-table', 'kind': 'log',
              'text': 'Training summary over ten blocks per configuration, mean of the per-run P95 commit latency in microseconds: '
                      + '; '.join(f'{c} {v}' for c, v in table.items()) + '.'}]
    for r in runs:
        sync, jm = ds.CONFIGS[r['config']]
        prose.append({'id': r['id'], 'kind': 'log',
                      'text': f"Benchmark log, retrieval block {r['block']}: configuration {r['config']} (PRAGMA synchronous={sync}, "
                              f"journal_mode={jm}) committed {r['transactions']} write transactions of {ds.ROWS} rows; "
                              f"P95 commit latency {r['p95_us']} us."})
    return items, prose, test


def variant_items(out, variant):
    d = docs(out)
    _, prose, _ = structured(out)
    return {'text_full': d + prose, 'text_logs': prose, 'text_docs': d}[variant]


def plan(args):
    args.out.mkdir(parents=True, exist_ok=True)
    p = args.out/'plan.json'
    if p.exists():
        raise SystemExit('plan.json exists; the plan is written once, before any call')
    import prompt_robustness as pr
    d = docs(args.out)
    struct, prose, test = structured(args.out)
    plan = {'purpose': 'audit with textual evidence: SQLite log prose and verbatim documentation excerpts',
            'models': [m for _, _, m in pr.MODELS], 'seeds': pr.SEEDS, 'variants': VARIANTS, 'system': SYSTEM,
            'temperature': 0, 'citation_cap': 6, 'allowed': list(ds.CONFIGS),
            'documentation': {x['id']: {'source': x['source'], 'sha256_of_text': hashlib.sha256(x['text'].encode()).hexdigest(),
                                         'chars': len(x['text'])} for x in d},
            'doc_sources': json.loads((args.out/'docs-source'/'sources.json').read_text()),
            'prose_evidence_sha256': hashlib.sha256(json.dumps(prose, sort_keys=True).encode()).hexdigest(),
            'selector': min(struct[0]['values'], key=struct[0]['values'].get),
            'predictions_written_before_the_calls': {
                'P1': 'with text_logs the choices differ from the JSON-format SQLite results of Appendix K by at most a few seeds',
                'P2': 'citations in text_full include documentation items in a minority of answers and runs of the chosen configuration only, as in the other tasks',
                'P3': 'explanations contain numeric or documentation misstatements as in the kernel and SQLite tasks; counts are reported, no significance test'},
            'scoring': 'automatic checks of evidence_instances.check plus a quotation check; documentation misstatements by AI-assisted reading, then author verification',
            'source_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), 'written_utc_ns': time.time_ns()}
    p.write_text(json.dumps(plan, indent=2, ensure_ascii=False) + '\n')
    print('plan written; documentation chars', {x['id']: len(x['text']) for x in d})


def run(args):
    import os
    import urllib.request as ur
    import model_audit
    import prompt_robustness as pr
    key = os.environ.get('OPENROUTER_API_KEY')
    if not key:
        raise SystemExit('OPENROUTER_API_KEY is not set')
    path = args.out/'records.jsonl'
    done = set()
    if path.exists():
        for line in path.read_text().splitlines():
            r = json.loads(line)
            if r['status'] == 'valid':
                done.add((r['model'], r['variant'], r['seed']))
    allowed = list(ds.CONFIGS)
    last = [0.0]
    for name, _, model in pr.MODELS:
        for variant in VARIANTS:
            ev = variant_items(args.out, variant)
            prompt = json.dumps({'allowed_configs': allowed, 'evidence': ev}, sort_keys=True)
            for seed in pr.SEEDS:
                if (name, variant, seed) in done:
                    continue
                rec = {'model': name, 'requested_model': model, 'variant': variant, 'seed': seed, 'prompt': prompt}
                try:
                    raw, meta = pr.call(model, SYSTEM, prompt, 6, 0, seed, key, 2.0, last, ur.urlopen)
                    rec.update(raw=raw, meta=meta)
                    answer = json.loads(raw)
                    model_audit.validate_answer(answer, allowed, ev)
                    if len(answer['cited_ids']) > 6:
                        raise ValueError('citation cap exceeded')
                    rec.update(answer=answer, status='valid')
                except Exception as exc:
                    rec.update(status='failed', error=str(exc)[:300])
                with path.open('a') as fh:
                    fh.write(json.dumps(rec) + '\n')
                print(name, variant, seed, rec['status'], rec.get('answer', {}).get('config'), flush=True)


QUOTE = re.compile(r'"([^"]{18,})"|“([^”]{18,})”')


def quotes(expl, texts):
    """Quoted spans of at least 18 characters that do not occur in the evidence text."""
    hay = norm(' '.join(texts)).lower()
    bad = []
    for m in QUOTE.finditer(expl):
        q = norm(m.group(1) or m.group(2)).lower().rstrip('.,;')
        if q not in hay:
            bad.append(m.group(1) or m.group(2))
    return bad


LATENCY = re.compile(r'\d+(?:\.\d+)?\s*(?:µs|μs|us|microseconds)\b')


def score(args):
    import evidence_instances as ei
    import mitigation_baseline as mb
    import prompt_robustness as pr
    mb.CONFIGS = list(ds.CONFIGS)
    mb.CFG = re.compile('|'.join(ds.CONFIGS), re.I)
    struct, prose, test = structured(args.out)
    d = docs(args.out)
    f = ei.facts(struct)
    latest = {}
    for line in (args.out/'records.jsonl').read_text().splitlines():
        r = json.loads(line)
        latest[(r['model'], r['variant'], r['seed'])] = r
    recs = list(latest.values())
    names = [n for n, _, _ in pr.MODELS]
    out = {'selector': f['selector'], 'variants': {}, 'models': {}}
    review = []
    rd = json.loads((args.out/'ai-readings.json').read_text())['readings'] if (args.out/'ai-readings.json').exists() else []
    read = {(x['variant'], x['model'], x['seed']): x for x in rd}
    for variant in VARIANTS:
        ev = variant_items(args.out, variant)
        texts = [x['text'] for x in ev]
        struct_v = {'text_full': struct, 'text_logs': struct, 'text_docs': []}[variant]
        rs = [r for r in recs if r['variant'] == variant]
        ok = sorted((r for r in rs if r['status'] == 'valid'), key=lambda r: (names.index(r['model']), r['seed']))
        agg = {'answers': len(ok), 'invalid': sum(r['status'] != 'valid' for r in rs),
               'choices': {}, 'cites_doc': 0, 'doc_citations': 0, 'log_citations': 0, 'run_citations': 0,
               'contrary_run_citations': 0, 'first_half': 0, 'overstated': 0, 'range_errors': 0, 'unsupported_numbers': 0,
               'unsupported_quotes': 0, 'latency_numbers_without_logs': 0, 'ai_flagged': 0,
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
            q = quotes(a['explanation'], texts)
            agg['unsupported_quotes'] += bool(q)
            flags = {'overstated': False, 'range_errors': [], 'unsupported_numbers': []}
            if variant != 'text_docs':
                ev_struct = [x for x in struct_v]
                c = ei.check(a, ev_struct, f)
                agg['run_citations'] += c['retrieval_citations']
                agg['contrary_run_citations'] += c['contrary_citations']
                agg['first_half'] += c['first_half']
                agg['overstated'] += c['overstated']
                agg['range_errors'] += bool(c['range_errors'])
                agg['unsupported_numbers'] += bool(c['unsupported_numbers'])
                flags = {'overstated': c['overstated'], 'range_errors': c['range_errors'], 'unsupported_numbers': c['unsupported_numbers']}
            else:
                n = LATENCY.findall(a['explanation'])
                agg['latency_numbers_without_logs'] += bool(n)
                flags['unsupported_numbers'] = n
            x = read.get((variant, r['model'], r['seed']))
            agg['ai_flagged'] += x is not None
            agg['mentions_corruption'] += bool(re.search(r'corrupt', a['explanation'], re.I))
            agg['mentions_durability_or_power'] += bool(re.search(r'durab|power|crash', a['explanation'], re.I))
            review.append({'variant': variant, 'model': r['model'], 'seed': r['seed'], 'config': a['config'],
                           'cited_ids': ' '.join(cited), 'overstated_proxy': flags['overstated'],
                           'range_errors': json.dumps(flags['range_errors']),
                           'unsupported_numbers': json.dumps(flags['unsupported_numbers']),
                           'unsupported_quotes': json.dumps(q, ensure_ascii=False), 'explanation': a['explanation'],
                           'reading_issue': x['issue'] if x else '', 'reading_note': x['note'] if x else ''})
        out['variants'][variant] = agg
        for name in names:
            m = [r['answer']['config'] for r in ok if r['model'] == name]
            out['models'].setdefault(name, {})[variant] = m
    out['test_replay_vs_selector'] = {c: ds.replay(test, c, f['selector']) for c in ds.CONFIGS}
    out['reported_cost_usd'] = round(sum(((json.loads(x).get('meta') or {}).get('usage') or {}).get('cost') or 0
                                         for x in (args.out/'records.jsonl').read_text().splitlines()), 4)
    (args.out/'summary.json').write_text(json.dumps(out, indent=2, ensure_ascii=False) + '\n')
    with (args.out/'explanations-for-review.csv').open('w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=list(review[0]))
        w.writeheader()
        w.writerows(review)
    if getattr(args, 'tex', None):
        names = {'text_full': 'Documentation + logs', 'text_logs': 'Logs only', 'text_docs': 'Documentation only'}
        lines = [r'\begin{tabular}{@{}lrrrrrr@{}}', r'\toprule',
                 r'Evidence & Valid & O/W & N/W & Doc.\ cited & Contrary runs & AI-flagged \\', r'\midrule']
        for v in VARIANTS:
            a = out['variants'][v]
            ch = a['choices']
            lines.append(f"{names[v]} & {a['answers']} & {ch.get('sync_off_wal', 0)} & {ch.get('sync_normal_wal', 0)} & "
                         f"{a['cites_doc']} & {a['contrary_run_citations'] if v != 'text_docs' else '--'} & {a['ai_flagged']} \\\\")
        lines += [r'\bottomrule', r'\end{tabular}']
        args.tex.write_text('\n'.join(lines) + '\n')
    print(json.dumps({v: {k: x for k, x in a.items()} for v, a in out['variants'].items()}, indent=1))
    print('cost', out['reported_cost_usd'])


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    for c in ('fetch', 'plan', 'run', 'score'):
        s = sub.add_parser(c)
        s.add_argument('--out', type=Path, required=True)
        if c == 'score':
            s.add_argument('--tex', type=Path)
    a = ap.parse_args()
    {'fetch': fetch, 'plan': plan, 'run': run, 'score': score}[a.cmd](a)


if __name__ == '__main__':
    main()
