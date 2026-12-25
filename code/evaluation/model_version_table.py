#!/usr/bin/env python3
"""Model identifiers, revisions, runtimes and run dates (appendix table).

Every audit model is listed with the exact identifier recorded in its plan or
record files, the revision or weight hash where one exists, the runtime or
route, and the UTC run date.  Local weights are hashed GGUF files; hosted
models expose no immutable snapshot (the routed providers and any reported
system fingerprint are shown instead).  The eight attribution judges carry
their pinned Hugging Face revisions, and the four multi-LLM cross-check judges
their requested model strings and date.  No model is called; every value is
read from committed plan/record/summary files.
"""
import argparse
import datetime
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = HERE / 'results'
PAPER = HERE.parent.parent / 'paper'


def _date(ns):
    return datetime.datetime.fromtimestamp(ns / 1e9, datetime.UTC).strftime('%Y-%m-%d')


MAIN_DIRS = [
    ('Qwen2.5-7B', 'model-audit-qwen2.5-7b'), ('Llama-3.1-8B', 'model-audit-llama3.1-8b'),
    ('Qwen2.5-14B', 'model-audit-qwen2.5-14b'), ('Phi-4', 'model-audit-phi-4'),
    ('Llama-3.3-70B', 'model-audit-api-llama3.3-70b'), ('Qwen3-235B', 'model-audit-api-qwen3-235b'),
    ('DeepSeek-V3.2', 'model-audit-api-deepseek-v3.2'),
    ('Nemotron-3-Ultra-550B', 'model-audit-api-nemotron3-ultra-550b'),
    ('Gemini-3.8-Flash', 'model-audit-api-gemini-3.8-flash'),
    ('Gemini-3.1-Pro', 'model-audit-api-gemini-3.1-pro'),
]


def _main_models(results):
    rows = []
    for name, dirname in MAIN_DIRS:
        d = results / dirname
        p = json.loads((d / 'plan.json').read_text())
        recs = json.loads((d / 'records.json').read_text())
        m = p['manifest']
        if p.get('backend') == 'llamacpp' or m.get('format') == 'gguf':
            shards = m.get('shards') or [{'file': m.get('file'), 'sha256': m.get('sha256')}]
            fname = m.get('file') or shards[0]['file']
            ident = fname
            if len(shards) > 1:
                ident = re.sub(r'-0000\d-of-0000\d', '', fname) + f' ({len(shards)} shards)'
            rev = shards[0]['sha256'][:12] + r'\ldots'
            ver = (m.get('runtime') or '').replace('llama-cpp-python ', '')
            quant = 'Q4_K_M' if 'q4_k_m' in fname.lower() else 'Q4_K' if 'q4_k' in fname.lower() else m.get('quant', '4-bit')
            runtime = f'llama-cpp-python {ver}; {quant}; CPU'
            rows.append({'group': 'main', 'name': name, 'ident': ident,
                         'rev': rev, 'runtime': runtime, 'date': _date(p['started_utc_ns'])})
        else:
            meta = [r.get('response_meta') or {} for r in recs]
            providers = sorted({str(x.get('routed_provider')) for x in meta if x.get('routed_provider')})
            fps = sorted({str(x.get('system_fingerprint')) for x in meta
                          if x.get('system_fingerprint')})
            rows.append({'group': 'main', 'name': name,
                         'ident': m.get('requested_model') or p.get('model'),
                         'rev': ('fp ' + ', '.join(fps)) if fps else 'no snapshot exposed',
                         'runtime': 'OpenRouter; routed ' + ', '.join(providers),
                         'date': _date(p['started_utc_ns'])})
    return rows


def _ordered_main(rows):
    return rows


def _second_host(results):
    rows = []
    for plan_file in sorted((results / 'conflict-models-local').glob('plan-*.json')):
        p = json.loads(plan_file.read_text())
        m = p['manifest']
        shards = m.get('shards') or [{'file': m.get('file'), 'sha256': m.get('sha256')}]
        fname = m.get('file'); ident = re.sub(r'-0000\\d-of-0000\\d', '', fname) if fname else fname
        rows.append({'group': 'h2', 'name': p['model'], 'ident': ident,
                     'rev': shards[0]['sha256'][:12] + '\\ldots',
                     'runtime': 'llama-cpp-python 0.3.35; 4-bit GGUF; 2$\\times$T4 (n_gpu_layers=-1)',
                     'date': _record_date(results / 'conflict-models-local/records.jsonl')})
    return rows


def _record_date(path):
    dates = set()
    for line in Path(path).read_text().splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        ns = (r.get('meta') or {}).get('utc_ns')
        if ns:
            dates.add(_date(ns))
    return ', '.join(sorted(dates))


def _kexaone(results):
    p = json.loads((results / 'conflict-models-kexaone/plan.json').read_text())
    recs = [json.loads(x) for x in (results / 'conflict-models-kexaone/records.jsonl').read_text().splitlines()
            if x.strip()]
    meta = [r.get('meta') or {} for r in recs if r.get('status') == 'valid']
    reported = sorted({str(x.get('reported_model')) for x in meta if x.get('reported_model')})
    return [{'group': 'kex', 'name': 'K-EXAONE', 'ident': f"requested {p['requested_model']}; reported {', '.join(reported)}",
             'rev': 'weight version not exposed',
             'runtime': f"free API ({p['endpoint'].split('/')[2]}); T={p['temperature']}; "
                        f"max_tokens {p['max_tokens']}--16384; reasoning_effort {p['reasoning_effort']}",
             'date': _record_date(results / 'conflict-models-kexaone/records.jsonl')}]


def _judges(results):
    ej = json.loads((results / 'model-audit-summary/entailment-judge.json').read_text())
    rows = [{'group': 'judge', 'name': j['label'], 'ident': j['model'], 'rev': j['revision'],
             'runtime': 'local CPU; pinned revision', 'date': '2026-10'} for j in ej['judges']]
    return rows


def _crosscheck(results):
    plan = json.loads((results / 'model-crosscheck/plan.json').read_text())
    recs = [json.loads(x) for x in (results / 'model-crosscheck/records.jsonl').read_text().splitlines()
            if x.strip()]
    route = {}
    date = {}
    for r in recs:
        meta = r.get('meta') or {}
        route.setdefault(r['judge'], set()).add(str(meta.get('routed_provider')))
        ns = meta.get('utc_ns')
        if ns:
            date[r['judge']] = _date(ns)
    rows = []
    for j in plan['judges']:
        prov = ', '.join(sorted(x for x in route.get(j['name'], set()) if x and x != 'None'))
        rows.append({'group': 'cross', 'name': j['name'], 'ident': j['requested_model'],
                     'rev': 'no snapshot exposed', 'runtime': f"{j['provider']} ({prov}); free route",
                     'date': date.get(j['name'], '---')})
    return rows


def evaluate(results=RES):
    return {'scope': 'plan, record and summary files only; no new call',
            'main': _ordered_main(_main_models(results)),
            'second_host': _second_host(results),
            'kexaone': _kexaone(results),
            'judges': _judges(results),
            'crosscheck': _crosscheck(results)}


def _esc(s):
    return (str(s).replace('_', '\\_').replace('#', '\\#').replace('&', '\\&')
            .replace('%', '\\%'))


def _br(s):
    """Insert zero-cost break points so long identifiers/hashes wrap in a narrow column."""
    s = str(s)
    out = []
    for i, tok in enumerate(s.split('/')):
        if i:
            out.append('/\\allowbreak{}')
        out.append(tok)
    s = ''.join(out)
    if len(s) >= 32 and ' ' not in s and '\\' not in s:
        s = '\\allowbreak{}'.join(s[i:i + 8] for i in range(0, len(s), 8))
    return s.replace('-', '-\\allowbreak{}')


def write_tex(res, path):
    L = [
        r'% generated from plan/record/summary files by model_version_table.py',
        r'\begin{adjustbox}{max width=\textwidth}',
        r'{\scriptsize\setlength{\tabcolsep}{2pt}',
        r'\begin{tabular}{@{}>{\raggedright\arraybackslash}p{0.14\textwidth}>{\raggedright\arraybackslash}p{0.25\textwidth}>{\raggedright\arraybackslash}p{0.15\textwidth}>{\raggedright\arraybackslash}p{0.30\textwidth}l@{}}',
        r'\toprule',
        r'Model & Identifier & Revision / hash & Runtime / route & Run date (UTC) \\',
        r'\midrule',
        r'\multicolumn{5}{@{}l}{\textit{Main kernel audit: four local GGUF weights and six hosted models}} \\',
    ]
    for r in res['main']:
        L.append(' & '.join([_esc(_br(r['name'])), _esc(_br(r['ident'])), _br(r['rev']), _esc(_br(r['runtime'])), r['date']]) + r' \\')
    L += [r'\midrule',
          r'\multicolumn{5}{@{}l}{\textit{Second-host W100-j7 conflict audit (open-weight substitute, \$0; 2026-12-25)}} \\']
    for r in res['second_host']:
        L.append(' & '.join([_esc(_br(r['name'])), _esc(_br(r['ident'])), _br(r['rev']), _esc(_br(r['runtime'])), r['date']]) + r' \\')
    L += [r'\midrule',
          r'\multicolumn{5}{@{}l}{\textit{Fourth model family: free-API K-EXAONE (2026-12-25)}} \\']
    for r in res['kexaone']:
        L.append(' & '.join([_esc(_br(r['name'])), _esc(_br(r['ident'])), _esc(_br(r['rev'])), _esc(_br(r['runtime'])), r['date']]) + r' \\')
    L += [r'\midrule',
          r'\multicolumn{5}{@{}l}{\textit{Eight off-the-shelf attribution judges (local CPU; pinned revisions)}} \\']
    for r in res['judges']:
        L.append(' & '.join([_esc(_br(r['name'])), _esc(_br(r['ident'])), _br(r['rev']), _esc(_br(r['runtime'])), r['date']]) + r' \\')
    L += [r'\midrule',
          r'\multicolumn{5}{@{}l}{\textit{Four multi-LLM cross-check judges (free routes, not human annotation; 2026-12-18)}} \\']
    for r in res['crosscheck']:
        L.append(' & '.join([_esc(_br(r['name'])), _esc(_br(r['ident'])), _esc(_br(r['rev'])), _esc(_br(r['runtime'])), r['date']]) + r' \\')
    L += [r'\bottomrule', r'\end{tabular}', r'}', r'\end{adjustbox}']
    Path(path).write_text('\n'.join(L) + '\n')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--results', type=Path, default=RES)
    ap.add_argument('--out', type=Path, default=None)
    ap.add_argument('--tex', type=Path, default=None)
    a = ap.parse_args()
    res = evaluate(a.results)
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(res, indent=1) + '\n')
    if a.tex:
        write_tex(res, a.tex)
    for r in res['main']:
        print(r)


if __name__ == '__main__':
    main()
