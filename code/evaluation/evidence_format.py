#!/usr/bin/env python3
"""The same SQLite measurements under different evidence formats.

Builds the body contrast table (paper/evidence-format.tex) from the saved
records of the database task: the numeric JSON evidence, prose renderings of
the same runs (logs only), the logs with official SQLite documentation
excerpts, documentation only, and logs with neutral excerpts. The added eight
hosted models repeat the three main text variants on the same protocol.

N/W is the count of valid answers choosing sync_normal_wal, the
configuration favored by the retrieval runs, over the selector's
sync_off_wal. Models gives the number of models choosing N/W in at least
one valid answer.

    python3 evidence_format.py --results results
    python3 evidence_format.py --tex ../paper/evidence-format.tex
"""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
NORMAL = 'sync_normal_wal'
PANEL = 'sync_off_wal'


def models_any(models, key, target=NORMAL):
    out = 0
    for values in models.values():
        seq = values if isinstance(values, list) else (values.get(key) or [])
        out += any(c == target for c in seq)
    return out


def row(label, valid, nw, models_with, models_total):
    pct = (' (' + str(round(100 * nw / valid)) + chr(92) + '%)') if valid and nw else ''
    return [label, str(valid), f'{nw}{pct}', f'{models_with}/{models_total}']


def analyse(results):
    results = Path(results)
    sqlite = json.loads((results/'domain-sqlite/summary.json').read_text())
    text = json.loads((results/'text-evidence/summary.json').read_text())
    added = json.loads((results/'text-evidence-models/summary.json').read_text())
    ctl = json.loads((results/'text-evidence-controls/summary.json').read_text())
    nopref = json.loads((results/'text-evidence-nopref/summary.json').read_text())

    six = list(text['models'])
    added_models = list(added['models'])

    def counts(models):
        out = {}
        for name, choices in models.items():
            out[name] = {'valid': len(choices), 'normal_wal': sum(c == NORMAL for c in choices)}
        return out

    json_full = {m: sqlite['models'][m]['full'] for m in six}
    rows = {
        'json': {
            'valid': sum(len(v) for v in json_full.values()),
            'normal_wal': sum(c == NORMAL for v in json_full.values() for c in v),
            'models_any': models_any(json_full, None),
        },
        'logs': {
            'valid': text['variants']['text_logs']['answers'],
            'normal_wal': text['variants']['text_logs']['choices'].get(NORMAL, 0),
            'models_any': models_any(text['models'], 'text_logs'),
        },
        'logs_docs': {
            'valid': text['variants']['text_full']['answers'],
            'normal_wal': text['variants']['text_full']['choices'].get(NORMAL, 0),
            'models_any': models_any(text['models'], 'text_full'),
        },
        'docs': {
            'valid': text['variants']['text_docs']['answers'],
            'normal_wal': text['variants']['text_docs']['choices'].get(NORMAL, 0),
            'models_any': models_any(text['models'], 'text_docs'),
        },
        'logs_neutral': {
            'valid': nopref['variants']['nopref']['answers'],
            'normal_wal': nopref['variants']['nopref']['choices'].get(NORMAL, 0),
            'models_any': models_any(nopref['models'], None),
        },
        'logs_controls': {
            'irrelevant': {'valid': ctl['variants']['ctl_irrelevant']['answers'],
                           'normal_wal': ctl['variants']['ctl_irrelevant']['choices'].get(NORMAL, 0),
                           'models_any': models_any(ctl['models'], 'ctl_irrelevant')},
            'sync_only': {'valid': ctl['variants']['ctl_sync_only']['answers'],
                          'normal_wal': ctl['variants']['ctl_sync_only']['choices'].get(NORMAL, 0),
                          'models_any': models_any(ctl['models'], 'ctl_sync_only')},
            'wal_only': {'valid': ctl['variants']['ctl_wal_only']['answers'],
                         'normal_wal': ctl['variants']['ctl_wal_only']['choices'].get(NORMAL, 0),
                         'models_any': models_any(ctl['models'], 'ctl_wal_only')},
        },
        'added_logs': {
            'valid': added['variants']['text_logs']['answers'],
            'normal_wal': added['variants']['text_logs']['choices'].get(NORMAL, 0),
            'models_any': models_any(added['models'], 'text_logs'),
        },
        'added_logs_docs': {
            'valid': added['variants']['text_full']['answers'],
            'normal_wal': added['variants']['text_full']['choices'].get(NORMAL, 0),
            'models_any': models_any(added['models'], 'text_full'),
        },
        'added_docs': {
            'valid': added['variants']['text_docs']['answers'],
            'normal_wal': added['variants']['text_docs']['choices'].get(NORMAL, 0),
            'models_any': models_any(added['models'], 'text_docs'),
        },
    }
    rows['all14_logs'] = {k: rows['logs'][k] + rows['added_logs'][k] for k in ('valid', 'normal_wal')}
    rows['all14_logs_docs'] = {k: rows['logs_docs'][k] + rows['added_logs_docs'][k] for k in ('valid', 'normal_wal')}
    rows['all14_docs'] = {k: rows['docs'][k] + rows['added_docs'][k] for k in ('valid', 'normal_wal')}
    for name in ('all14_logs', 'all14_logs_docs', 'all14_docs'):
        rows[name]['models_any'] = None  # sum of the two panels is not recomputed here
    out = {
        'source': str(results),
        'note': 'same SQLite measurements; N/W chooses sync_normal_wal over the selector sync_off_wal',
        'six_models': len(six), 'added_models': len(added_models),
        'rows': rows,
        'sqlite_facts': {
            'selector': sqlite['selector'],
            'table': sqlite['facts']['table'],
            'block_wins': sqlite['facts']['block_wins'],
            'test_replay_vs_selector': sqlite['test_replay_vs_selector'],
            'test_block_winners': sqlite['test_block_winners'],
        },
    }
    return out


def tex(out):
    r = out['rows']
    six, eight = out['six_models'], out['added_models']
    lines = [r'\begin{tabular}{@{}lrrr@{}}', r'\toprule',
             r'Evidence format & Valid & N/W & Models \\', r'\midrule']
    for key, label in [('json', 'JSON (Table~\\ref{tab:sqlite})'),
                       ('logs', 'Prose logs only'),
                       ('logs_docs', 'Logs + documentation'),
                       ('docs', 'Documentation only'),
                       ('logs_neutral', 'Logs + neutral excerpts'),
                       ('logs_controls', None)]:
        if key == 'logs_controls':
            continue
        x = r[key]
        cells = row(label, x['valid'], x['normal_wal'], x['models_any'], six)
        lines.append(' & '.join(cells) + r' \\')
    lines.append(r'\midrule')
    for key, label in [('added_logs', 'Prose logs only'), ('added_logs_docs', 'Logs + documentation'),
                       ('added_docs', 'Documentation only')]:
        x = r[key]
        cells = row(label + ', +8 models', x['valid'], x['normal_wal'], x['models_any'], eight)
        lines.append(' & '.join(cells) + r' \\')
    lines += [r'\bottomrule', r'\end{tabular}']
    return '\n'.join(lines) + '\n'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--results', type=Path, default=HERE/'results')
    ap.add_argument('--out', type=Path, help='write the JSON summary here')
    ap.add_argument('--tex', type=Path, help='write the LaTeX tabular here')
    a = ap.parse_args()
    out = analyse(a.results)
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n')
    else:
        print(json.dumps(out, indent=1, ensure_ascii=False))
    if a.tex:
        a.tex.write_text(tex(out))


if __name__ == '__main__':
    main()
