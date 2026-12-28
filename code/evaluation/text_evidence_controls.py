#!/usr/bin/env python3
"""Control runs for the documentation effect in text_evidence.py.

text_evidence.py found that adding SQLite documentation excerpts to the prose logs moved the choice from
10/30 sync_normal_wal (logs only) to 0/28. That could come from what the documentation says or from added
length and an authoritative-looking source. Three variants isolate it; each keeps the 41 prose log items:

* ctl_irrelevant  logs + three verbatim excerpts of the same pragma page on unrelated pragmas (encoding,
                  foreign_keys, application_id), cut to the character lengths of the three real excerpts
* ctl_sync_only   logs + doc-synchronous
* ctl_wal_only    logs + doc-journal-mode + doc-wal

Same models, system prompt, schema, six-citation cap, temperature 0 and seeds as text_evidence.py. The plan
(plan.json) with its predictions is written before any call. Scoring reuses text_evidence.score's checks.

    python3 text_evidence_controls.py plan --out results/text-evidence-controls
    OPENROUTER_API_KEY=... python3 text_evidence_controls.py run --out results/text-evidence-controls
    python3 text_evidence_controls.py score --out results/text-evidence-controls
"""
import argparse
import hashlib
import json
import re
import time
from pathlib import Path

import domain_sqlite as ds
import text_evidence as te

HERE = Path(__file__).resolve().parent
SRC = HERE/'results/text-evidence'
VARIANTS = ['ctl_irrelevant', 'ctl_sync_only', 'ctl_wal_only']
UNREL = [('doc-encoding', 'PRAGMA encoding PRAGMA encoding;'), ('doc-foreign-keys', 'PRAGMA foreign_keys PRAGMA foreign_keys;'),
         ('doc-application-id', 'PRAGMA application_id PRAGMA schema.application_id;')]


def cut(text, start, n):
    """Verbatim span from `start`, ended at the last sentence end within n characters."""
    i = text.index(start)
    seg = text[i:i + n]
    j = max(seg.rfind('. '), seg.rfind('.'))
    return seg[:j + 1] if j > n // 2 else seg


def doc_items():
    real = te.docs(SRC)
    pages = te.norm(te.page_text(SRC/'docs-source/pragma.html'))
    target = [len(x['text']) for x in real]
    irr = [{'id': did, 'kind': 'doc', 'text': cut(pages, a, n), 'source': te.SOURCES['pragma']}
           for (did, a), n in zip(UNREL, target)]
    return real, irr


def variant_items(variant):
    real, irr = doc_items()
    _, prose, _ = te.structured(SRC)
    r = {x['id']: x for x in real}
    return {'ctl_irrelevant': irr + prose, 'ctl_sync_only': [r['doc-synchronous']] + prose,
            'ctl_wal_only': [r['doc-journal-mode'], r['doc-wal']] + prose}[variant]


def plan(args):
    args.out.mkdir(parents=True, exist_ok=True)
    p = args.out/'plan.json'
    if p.exists():
        raise SystemExit('plan.json exists; written once, before any call')
    import prompt_robustness as pr
    real, irr = doc_items()
    plan = {'purpose': 'separate the documentation effect of text_evidence.py from added length and source authority',
            'models': [m for _, _, m in pr.MODELS], 'seeds': pr.SEEDS, 'variants': VARIANTS, 'system': te.SYSTEM,
            'temperature': 0, 'citation_cap': 6,
            'reference_results_from_text_evidence': {'text_logs_normal_wal': '10/30', 'text_full_normal_wal': '0/28'},
            'irrelevant_excerpts': {x['id']: {'chars': len(x['text']), 'sha256_of_text': hashlib.sha256(x['text'].encode()).hexdigest()} for x in irr},
            'real_excerpt_chars': {x['id']: len(x['text']) for x in real},
            'predictions_written_before_the_calls': {
                'Q1': 'ctl_irrelevant stays near logs-only: at least 5 of 30 answers choose sync_normal_wal (length and authority alone do not remove the departure)',
                'Q2': 'ctl_sync_only has at most 3 of 30 sync_normal_wal (the synchronous excerpt carries the effect)',
                'Q3': 'ctl_wal_only has at least 5 of 30 sync_normal_wal (the WAL excerpts alone do not remove the departure)'},
            'scoring': 'choice counts per variant and model; same automatic checks as text_evidence.py; no significance test (5 seeds x 6 models, temperature 0)',
            'source_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), 'written_utc_ns': time.time_ns()}
    p.write_text(json.dumps(plan, indent=2, ensure_ascii=False) + '\n')
    print({x['id']: len(x['text']) for x in irr}, {x['id']: len(x['text']) for x in real})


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
            ev = variant_items(variant)
            prompt = json.dumps({'allowed_configs': allowed, 'evidence': ev}, sort_keys=True)
            for seed in pr.SEEDS:
                if (name, variant, seed) in done:
                    continue
                rec = {'model': name, 'requested_model': model, 'variant': variant, 'seed': seed, 'prompt': prompt}
                try:
                    raw, meta = pr.call(model, te.SYSTEM, prompt, 6, 0, seed, key, 2.0, last, ur.urlopen)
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


def score(args):
    import evidence_instances as ei
    import prompt_robustness as pr
    struct, _, test = te.structured(SRC)
    f = ei.facts(struct)
    latest = {}
    for line in (args.out/'records.jsonl').read_text().splitlines():
        r = json.loads(line)
        latest[(r['model'], r['variant'], r['seed'])] = r
    names = [n for n, _, _ in pr.MODELS]
    out = {'selector': f['selector'], 'variants': {}, 'models': {}}
    rows = []
    for v in VARIANTS:
        ev = variant_items(v)
        texts = [x['text'] for x in ev]
        kinds = {x['id']: x['kind'] for x in ev}
        rs = [r for r in latest.values() if r['variant'] == v]
        ok = sorted((r for r in rs if r['status'] == 'valid'), key=lambda r: (names.index(r['model']), r['seed']))
        a = {'answers': len(ok), 'invalid': sum(r['status'] != 'valid' for r in rs), 'choices': {}, 'cites_doc': 0,
             'contrary_run_citations': 0, 'overstated': 0, 'range_errors': 0, 'unsupported_numbers': 0,
             'unsupported_quotes': 0}
        for r in ok:
            ans = r['answer']
            a['choices'][ans['config']] = a['choices'].get(ans['config'], 0) + 1
            a['cites_doc'] += any(kinds[c] == 'doc' for c in ans['cited_ids'])
            c = ei.check(ans, struct, f)
            a['contrary_run_citations'] += c['contrary_citations']
            a['overstated'] += c['overstated']
            a['range_errors'] += bool(c['range_errors'])
            a['unsupported_numbers'] += bool(c['unsupported_numbers'])
            q = te.quotes(ans['explanation'], texts)
            a['unsupported_quotes'] += bool(q)
            rows.append({'variant': v, 'model': r['model'], 'seed': r['seed'], 'config': ans['config'],
                         'cited_ids': ' '.join(ans['cited_ids']), 'unsupported_quotes': json.dumps(q, ensure_ascii=False),
                         'explanation': ans['explanation'], 'reading_issue': '', 'reading_note': ''})
        out['variants'][v] = a
        for n in names:
            out['models'].setdefault(n, {})[v] = [r['answer']['config'] for r in ok if r['model'] == n]
    out['reported_cost_usd'] = round(sum(((json.loads(x).get('meta') or {}).get('usage') or {}).get('cost') or 0
                                         for x in (args.out/'records.jsonl').read_text().splitlines()), 4)
    (args.out/'summary.json').write_text(json.dumps(out, indent=2, ensure_ascii=False) + '\n')
    import csv
    with (args.out/'explanations-for-review.csv').open('w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    if args.tex:
        nm = {'ctl_irrelevant': 'Logs + unrelated excerpts', 'ctl_sync_only': 'Logs + synchronous excerpt',
              'ctl_wal_only': 'Logs + journal/WAL excerpts'}
        ref = [('Logs only', 30, 20, 10, 0), ('Documentation + logs', 28, 28, 0, 14)]
        L = [r'\begin{tabular}{@{}lrrrr@{}}', r'\toprule', r'Evidence & Valid & O/W & N/W & Doc.\ cited \\', r'\midrule']
        L += [' & '.join(map(str, [a, b, c, d, e])) + r' \\' for a, b, c, d, e in ref]
        L.append(r'\midrule')
        for v in VARIANTS:
            a = out['variants'][v]
            L.append(f"{nm[v]} & {a['answers']} & {a['choices'].get('sync_off_wal', 0)} & {a['choices'].get('sync_normal_wal', 0)} & {a['cites_doc']} \\\\")
        L += [r'\bottomrule', r'\end{tabular}']
        args.tex.write_text('\n'.join(L) + '\n')
    print(json.dumps(out['variants'], indent=1), out['reported_cost_usd'])


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    for c in ('plan', 'run', 'score'):
        sp = sub.add_parser(c)
        sp.add_argument('--out', type=Path, required=True)
        if c == 'score':
            sp.add_argument('--tex', type=Path)
    a = ap.parse_args()
    {'plan': plan, 'run': run, 'score': score}[a.cmd](a)


if __name__ == '__main__':
    main()
