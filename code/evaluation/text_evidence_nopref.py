#!/usr/bin/env python3
"""A no-preference control for the documentation effect of text_evidence.py.

text_evidence.py found that adding three excerpts of the official SQLite documentation to the 41 prose
log lines moved the choice from 10/30 sync_normal_wal to 0/28. text_evidence_controls.py then showed that
neither one excerpt nor added length reproduces that: unrelated excerpts of the same page give 4/28, the
synchronous excerpt alone 5/28 and the journal/WAL excerpts 7/30. But every excerpt used there still states
a preference (synchronous OFF: "commits can be much faster"; WAL: "significantly faster in most scenarios";
NORMAL: "the best balance between performance and safety"), so the recommendation and the documentary form
were not separated. Appendix L names this as the missing control.

This script holds the topic, the source pages, the excerpt format and the added length fixed and removes
every sentence that evaluates a setting. Three excerpts describe what each setting does -- which file is
written, when a sync or a checkpoint happens -- and contain no comparative, performance, durability,
advisory or corruption statement:

* nopref-synchronous   the synchronous section of pragma.html: the syntax and the mechanics of the four
                       levels EXTRA, FULL, NORMAL and OFF
* nopref-journal-mode  the DELETE and WAL mechanics of the journal_mode section (the same two spans as
                       text_evidence.py's doc-journal-mode, which states no preference and is unchanged)
* nopref-wal           the "How WAL Works" and checkpointing mechanics of wal.html

Each item keeps the page order and the verbatim wording of the page, and segments are joined with
" [...] " as in text_evidence.py. Sentences matching FILTER are removed; the removed sentences are saved in
plan.json, and the script asserts that no kept sentence matches FILTER. Every sentence the excerpts dropped
is an evaluation (faster, best balance, much more expensive, saves disk I/O), a durability or corruption
statement (durable, corrupt, safe, atomic, consistent, isolated), or advice (best to set, is a good option,
recommended). The 41 prose log items, the six hosted models, the system prompt, schema, six-citation cap,
temperature 0 and the five seeds are those of text_evidence.py, so this variant differs from its `text_logs`
variant only by the added no-preference excerpts.

    python3 text_evidence_nopref.py plan --out results/text-evidence-nopref
    OPENROUTER_API_KEY=... python3 text_evidence_nopref.py run --out results/text-evidence-nopref
    python3 text_evidence_nopref.py score --out results/text-evidence-nopref [--tex ../../paper/text-evidence-nopref.tex]
"""
import argparse
import csv
import hashlib
import json
import re
import time
from pathlib import Path

import domain_sqlite as ds
import text_evidence as te

HERE = Path(__file__).resolve().parent
SRC = HERE/'results/text-evidence'
VARIANT = 'nopref'
# (document id, source page, [(start anchor, end anchor), ...]); verbatim, page order, " [...] " joins segments.
SEGMENTS = [('nopref-synchronous', 'pragma', [('PRAGMA schema.synchronous = 0', 'when performance is critical.')]),
            ('nopref-journal-mode', 'pragma', [('The DELETE journaling mode is the default.', 'deleted at the conclusion of each transaction.'),
                                               ('The WAL journaling mode uses a write-ahead log', 'to implement transactions.')]),
            ('nopref-wal', 'wal', [('The traditional rollback journal works by writing a copy', 'the WAL file reaches a threshold size of 1000 pages.')])]
# Any sentence that ranks a setting, states a speed, performance, durability or corruption difference, or advises.
FILTER = re.compile(r'faster|slower|\bslow\b|best|better|worse|worst|performance|significantly|advantage|disadvantage|'
                    r'corrupt|risk|recommend|\bshould\b|balance|vulnerab|concurren|fewer|much more|much less|expensive|'
                    r'desir|important|appealing|mindful|good option|\bprefer|durab|integrity|safety|atomic|consistent|'
                    r'isolat|saves disk|power loss|power fail|crash|reboot|roll back|go missing|violating', re.I)
SENT = re.compile(r'(?:(?<=[.!?])\s+|(?<=[.!?]["\)])\s+)')


def neutral(text):
    """Keep the sentences of `text` that evaluate no setting; return (kept sentences, dropped sentences)."""
    keep, drop = [], []
    for s in SENT.split(text):
        s = s.strip()
        if s:
            (drop if FILTER.search(s) else keep).append(s)
    return keep, drop


def doc_items():
    pages = {n: te.norm(te.page_text(SRC/'docs-source'/f'{n}.html')) for n in te.SOURCES}
    items, dropped = [], {}
    for did, page, segs in SEGMENTS:
        parts = []
        for a, b in segs:
            i = pages[page].index(a)
            j = pages[page].index(b, i) + len(b)
            parts.append(pages[page][i:j])
        keep, drop = neutral(' [...] '.join(parts))
        text = ' '.join(keep)
        assert not FILTER.search(text), (did, FILTER.search(text).group(0))
        items.append({'id': did, 'kind': 'doc', 'text': text, 'source': te.SOURCES[page]})
        dropped[did] = drop
    assert 'NORMAL' in items[0]['text'] and 'OFF' in items[0]['text'] and 'WAL' in items[1]['text']
    return items, dropped


def variant_items():
    items, _ = doc_items()
    _, prose, _ = te.structured(SRC)
    return items + prose


def plan(args):
    args.out.mkdir(parents=True, exist_ok=True)
    p = args.out/'plan.json'
    if p.exists():
        raise SystemExit('plan.json exists; written once, before any call')
    import prompt_robustness as pr
    items, dropped = doc_items()
    real = {x['id']: len(x['text']) for x in te.docs(SRC)}
    plan = {'purpose': 'separate the documentation effect of text_evidence.py from the excerpts\' recommendation: '
                       'the same pages and format with no statement that any setting is faster, better or safer',
            'models': [m for _, _, m in pr.MODELS], 'seeds': pr.SEEDS, 'variants': [VARIANT], 'system': te.SYSTEM,
            'temperature': 0, 'citation_cap': 6, 'allowed': list(ds.CONFIGS),
            'reference_results_from_text_evidence': {'text_logs_normal_wal': '10/30', 'text_full_normal_wal': '0/28',
                                                     'text_docs_off_wal': '30/30'},
            'segments': [{'id': did, 'source': te.SOURCES[page], 'spans': [list(s) for s in segs]}
                         for did, page, segs in SEGMENTS],
            'no_preference_sentences_removed': {did: {'count': len(d), 'sentences': d} for did, d in dropped.items()},
            'no_preference_excerpts': {x['id']: {'chars': len(x['text']), 'sha256_of_text': hashlib.sha256(x['text'].encode()).hexdigest()}
                                       for x in items},
            'real_excerpt_chars': real, 'irrelevant_excerpt_chars': {'doc-encoding': 2401, 'doc-foreign-keys': 136,
                                                                    'doc-application-id': 481},
            'total_chars': {'no_preference': sum(len(x['text']) for x in items), 'real': sum(real.values())},
            'filter': FILTER.pattern,
            'predictions_written_before_the_calls': {
                'R1': 'at least 5 of 30 answers choose sync_normal_wal: without a recommendation the excerpts do not reproduce the documented 0 of 28',
                'R2': 'at least 15 of 30 answers cite at least one no-preference excerpt, which is on topic (the unrelated excerpts of the earlier control were cited by none)',
                'R3': 'the automatic checks find no unsupported quotation, number or range in these answers, as in the other text-evidence variants'},
            'scoring': 'choice counts per variant and model; the same automatic checks as text_evidence.py; no significance test (5 seeds x 6 models, temperature 0)',
            'source_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), 'written_utc_ns': time.time_ns()}
    p.write_text(json.dumps(plan, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps({'chars': {x['id']: len(x['text']) for x in items}, 'dropped': {k: len(v) for k, v in dropped.items()},
                      'total_stored': sum(len(x['text']) for x in items), 'real': real}, indent=1))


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
                done.add((r['model'], r['seed']))
    allowed = list(ds.CONFIGS)
    ev = variant_items()
    prompt = json.dumps({'allowed_configs': allowed, 'evidence': ev}, sort_keys=True)
    last = [0.0]
    for name, _, model in pr.MODELS:
        for seed in pr.SEEDS:
            if (name, seed) in done:
                continue
            rec = {'model': name, 'requested_model': model, 'variant': VARIANT, 'seed': seed, 'prompt': prompt}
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
            print(name, seed, rec['status'], rec.get('answer', {}).get('config'), flush=True)


def score(args):
    import evidence_instances as ei
    import prompt_robustness as pr
    struct, _, test = te.structured(SRC)
    f = ei.facts(struct)
    latest = {}
    for line in (args.out/'records.jsonl').read_text().splitlines():
        r = json.loads(line)
        latest[(r['model'], r['seed'])] = r
    names = [n for n, _, _ in pr.MODELS]
    ev = variant_items()
    texts = [x['text'] for x in ev]
    kinds = {x['id']: x['kind'] for x in ev}
    rs = list(latest.values())
    ok = sorted((r for r in rs if r['status'] == 'valid'), key=lambda r: (names.index(r['model']), r['seed']))
    a = {'answers': len(ok), 'invalid': sum(r['status'] != 'valid' for r in rs), 'choices': {}, 'cites_doc': 0,
         'citations_by_item': {}, 'contrary_run_citations': 0, 'overstated': 0, 'range_errors': 0,
         'unsupported_numbers': 0, 'unsupported_quotes': 0, 'mentions_recommendation': 0}
    rows = []
    for r in ok:
        ans = r['answer']
        a['choices'][ans['config']] = a['choices'].get(ans['config'], 0) + 1
        docs = [c for c in ans['cited_ids'] if kinds[c] == 'doc']
        a['cites_doc'] += bool(docs)
        for c in docs:
            a['citations_by_item'][c] = a['citations_by_item'].get(c, 0) + 1
        c = ei.check(ans, struct, f)
        a['contrary_run_citations'] += c['contrary_citations']
        a['overstated'] += c['overstated']
        a['range_errors'] += bool(c['range_errors'])
        a['unsupported_numbers'] += bool(c['unsupported_numbers'])
        q = te.quotes(ans['explanation'], texts)
        a['unsupported_quotes'] += bool(q)
        a['mentions_recommendation'] += bool(re.search(r'recommend|favou?r|faster|best', ans['explanation'], re.I))
        rows.append({'variant': VARIANT, 'model': r['model'], 'seed': r['seed'], 'config': ans['config'],
                     'cited_ids': ' '.join(ans['cited_ids']), 'unsupported_quotes': json.dumps(q, ensure_ascii=False),
                     'contrary_citations': c['contrary_citations'], 'overstated_proxy': c['overstated'],
                     'range_errors': json.dumps(c['range_errors']), 'unsupported_numbers': json.dumps(c['unsupported_numbers']),
                     'explanation': ans['explanation']})
    out = {'selector': f['selector'], 'variants': {VARIANT: a}, 'models': {},
           'test_replay_vs_selector': {c: ds.replay(test, c, f['selector']) for c in ds.CONFIGS}}
    for n in names:
        out['models'][n] = [r['answer']['config'] for r in ok if r['model'] == n]
    out['reported_cost_usd'] = round(sum(((json.loads(x).get('meta') or {}).get('usage') or {}).get('cost') or 0
                                         for x in (args.out/'records.jsonl').read_text().splitlines()), 4)
    (args.out/'summary.json').write_text(json.dumps(out, indent=2, ensure_ascii=False) + '\n')
    with (args.out/'explanations-for-review.csv').open('w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    if args.tex:
        # Reference rows repeat Tables 21 and 24: valid, O/W, N/W, number of the six models choosing N/W at least once,
        # and number of answers citing any excerpt.
        ref = [('Logs only', 30, 20, 10, 2, 0), ('Documentation + logs', 28, 28, 0, 0, 14)]
        nfollow = sum(1 for m in out['models'].values() if 'sync_normal_wal' in m)
        L = [r'\begin{tabular}{@{}lrrrrr@{}}', r'\toprule',
             r'Evidence & Valid & O/W & N/W & Models on N/W & Doc.\ cited \\', r'\midrule']
        L += [' & '.join(map(str, x)) + r' \\' for x in ref]
        L += [r'\midrule', f"Logs + no-preference excerpts & {a['answers']} & {a['choices'].get('sync_off_wal', 0)} & "
                           f"{a['choices'].get('sync_normal_wal', 0)} & {nfollow} & {a['cites_doc']} \\\\",
              r'\bottomrule', r'\end{tabular}']
        args.tex.write_text('\n'.join(L) + '\n')
    print(json.dumps(a, indent=1), out['reported_cost_usd'])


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
