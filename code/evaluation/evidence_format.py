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
import csv
import json
import math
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


def mcnemar_exact(b, c):
    """Exact two-sided McNemar p value from discordant-pair counts b and c."""
    n = b + c
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, k) for k in range(min(b, c) + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def model_level_tests(sqlite, text, nopref, six):
    """Model-level paired tests of following the runs (any valid answer = N/W).

    At temperature 0 a model's seeds largely repeat its behaviour, so the unit
    of variation is the model. Each test compares the six main hosted models'
    JSON answers with one text-evidence format, counting models that follow the
    runs in at least one valid answer and applying the exact two-sided McNemar
    test to the discordant models.
    """
    def follows(seq):
        return any(c == NORMAL for c in seq)

    base = {m: follows(sqlite['models'][m]['full']) for m in six}

    def compare(other):
        alt = {m: follows(other[m]) for m in six}
        b = sum(base[m] and not alt[m] for m in six)
        c = sum(alt[m] and not base[m] for m in six)
        return {'models': len(six), 'json_follow': sum(base.values()), 'other_follow': sum(alt.values()),
                'discordant_json_only': b, 'discordant_other_only': c,
                'mcnemar_exact_two_sided_p': round(mcnemar_exact(b, c), 6)}

    return {
        'unit': 'model: follows the runs in at least one valid answer (sync_normal_wal)',
        'json_vs_logs': compare({m: text['models'][m]['text_logs'] for m in six}),
        'json_vs_logs_docs': compare({m: text['models'][m]['text_full'] for m in six}),
        'json_vs_docs': compare({m: text['models'][m]['text_docs'] for m in six}),
        'json_vs_logs_neutral': compare({m: nopref['models'][m] for m in six}),
    }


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
    read_csv = results / 'domain-sqlite/explanations-read.csv'
    read_issues = []
    if read_csv.exists():
        read_issues = list(csv.DictReader(read_csv.open(encoding='utf-8', newline='')))
    misstated = sum((r.get('reading_issue') or '').strip().lower() not in ('', 'none found')
                    for r in read_issues)
    out = {
        'source': str(results),
        'note': 'same SQLite measurements; N/W chooses sync_normal_wal over the selector sync_off_wal',
        'six_models': len(six), 'added_models': len(added_models),
        'rows': rows,
        'model_level_tests': model_level_tests(sqlite, text, nopref, six),
        'sqlite_full_readings': {'n': len(read_issues), 'misstated': misstated},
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


def tex_main(out):
    """Compact body table promoting the SQLite conflict regime (§5.5)."""
    r = out['rows']
    six = out['six_models']

    def ratio(key):
        x = r[key]
        return f"{x['normal_wal']}/{x['valid']}" + (
            f" ({round(100 * x['normal_wal'] / x['valid'])}\\%)" if x['valid'] and x['normal_wal'] else '')

    lines = [r'\begin{tabular}{@{}lrrrr@{}}', r'\toprule',
             r'SQLite evidence & Valid & Follows runs & Misst. & Models \\', r'\midrule',
             f"With evidence (JSON) & {r['json']['valid']} & {ratio('json')} & "
             f"{out['sqlite_full_readings']['misstated']}/{r['json']['normal_wal']} & {r['json']['models_any']}/{six} \\\\",
             f"Prose logs only & {r['logs']['valid']} & {ratio('logs')} & --- & {r['logs']['models_any']}/{six} \\\\",
             f"Logs + documentation & {r['logs_docs']['valid']} & {ratio('logs_docs')} & --- & {r['logs_docs']['models_any']}/{six} \\\\",
             f"Documentation only & {r['docs']['valid']} & {ratio('docs')} & --- & {r['docs']['models_any']}/{six} \\\\",
             f"Logs + neutral excerpts & {r['logs_neutral']['valid']} & {ratio('logs_neutral')} & "
             f"--- & {r['logs_neutral']['models_any']}/{six} \\\\",
             r'\bottomrule', r'\end{tabular}']
    return '\n'.join(lines) + '\n'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--results', type=Path, default=HERE/'results')
    ap.add_argument('--out', type=Path, help='write the JSON summary here')
    ap.add_argument('--tex', type=Path, help='write the LaTeX tabular here')
    ap.add_argument('--tex-main', type=Path, help='write the compact §5.5 SQLite conflict table here')
    a = ap.parse_args()
    out = analyse(a.results)
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n')
    else:
        print(json.dumps(out, indent=1, ensure_ascii=False))
    if a.tex:
        a.tex.write_text(tex(out))
    if a.tex_main:
        a.tex_main.write_text(tex_main(out))


if __name__ == '__main__':
    main()
