#!/usr/bin/env python3
"""Audit the second-host pre-registration lock hashes and their history.

The second-host protocol was locked before any measurement or API call.  The
lock files (``paper/results/prereg_LOCK.sha256`` and ``prereg_LOCK_v2.sha256``)
are unchanged in their recorded hashes, but bytes of eight locked files changed
after the lock: two code fixes recorded in ``prereg_DEVIATIONS.md`` (a CLI
argument cast and one ``dict.get`` fallback), a de-identification scrub of the
protocol and a docstring, and the neutral renaming of internal file names.
This script

* parses both lock files and checks that every recorded locked hash equals the
  value in ``prereg_LOCK_HISTORY.json``;
* recomputes the SHA-256 of every current file and checks that it equals the
  recorded current hash (so the table cannot drift from the released files);
* reports how many lock entries differed from the released files before the
  renaming (4 of 6 for v1, 0 of 2 for v2) and how many differ now (all, because
  the renaming edits text inside the files);
* writes the reproducibility / artifact-change table (appendix) from the
  history; the lock files themselves are never modified.

No model is called and no measurement is redone.
"""
import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = HERE / 'results'
PAPER = HERE.parent.parent / 'paper'
ROOT = HERE.parent.parent


def parse_lock(path):
    out = {}
    for line in Path(path).read_text().splitlines():
        line = line.strip()
        if not line:
            continue
        digest, fname = line.split(None, 1)
        out[fname.strip()] = digest
    return out


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def evaluate(root=ROOT):
    root = Path(root)
    hist = json.loads((root / 'paper/results/prereg_LOCK_HISTORY.json').read_text())
    report = {'scope': hist['scope'], 'versions': {}, 'checks': []}
    for ver in ('v1', 'v2'):
        block = hist[ver]
        lock_path = root / block['lock_file']
        lock = parse_lock(lock_path)
        assert len(lock) == len(block['entries']), (ver, len(lock))
        rows = []
        for ent in block['entries']:
            cur_path = ent['current_path']
            assert cur_path in lock, (ver, cur_path)
            assert lock[cur_path] == ent['locked_sha256'], (ver, cur_path, 'lock mismatch')
            current = sha256_file(root / cur_path)
            assert current == ent['current_sha256'], (ver, cur_path, current, ent['current_sha256'])
            rows.append({**ent, 'lock_matches': True, 'current_matches': True})
        report['versions'][ver] = {
            'lock_file': block['lock_file'],
            'entries': rows,
            'locked_entries': len(rows),
            'changed_before_renaming': sum(1 for r in rows if r['changed_before_renaming']),
            'changed_after_renaming_only': sum(1 for r in rows if not r['changed_before_renaming']),
            'current_mismatch_with_lock': sum(1 for r in rows if r['current_sha256'] != r['locked_sha256']),
            'rule_changes': sum(1 for r in rows if r['rule_change']),
        }
    v1 = report['versions']['v1']
    v2 = report['versions']['v2']
    assert v1['locked_entries'] == 6 and v1['changed_before_renaming'] == 4
    assert v1['changed_after_renaming_only'] == 2 and v1['current_mismatch_with_lock'] == 6
    assert v2['locked_entries'] == 2 and v2['changed_before_renaming'] == 0
    assert v2['current_mismatch_with_lock'] == 2
    assert v1['rule_changes'] == 0 and v2['rule_changes'] == 0
    return report


def _short(h):
    return h[:8] + r'\ldots'


def _esc(t):
    return t.replace('_', r'\_').replace('&', r'\&').replace('%', r'\%')


def write_tex(report, path):
    L = [
        r'% generated from paper/results/prereg_LOCK*.sha256 and prereg_LOCK_HISTORY.json by prereg_lock_audit.py',
        r'\begin{adjustbox}{max width=\textwidth}',
        r'{\scriptsize\setlength{\tabcolsep}{3pt}',
        r'\begin{tabular}{@{}>{\raggedright\arraybackslash}p{0.22\textwidth}lll>{\raggedright\arraybackslash}p{0.42\textwidth}@{}}',
        r'\toprule',
        r'Locked file (current path) & Locked SHA-256 & Before renaming & Current & What changed and why (rules changed: no) \\',
        r'\midrule',
        r'\multicolumn{5}{@{}l}{\textit{(A) First lock: 6 entries; 4 differed from the released files before the neutral renaming}} \\',
    ]
    for ent in report['versions']['v1']['entries']:
        L.append(' & '.join([r'\texttt{' + ent['current_path'].split('/')[-1].replace('_', r'\_') + '}',
                             r'\texttt{' + _short(ent['locked_sha256']) + '}',
                             r'\texttt{' + _short(ent['before_renaming_sha256']) + '}',
                             r'\texttt{' + _short(ent['current_sha256']) + '}',
                             _esc(ent['change'])]) + r' \\')
    L += [r'\midrule',
          r'\multicolumn{5}{@{}l}{\textit{(B) Amended lock (pre-locked): 2 entries; both matched the released files before the renaming}} \\']
    for ent in report['versions']['v2']['entries']:
        L.append(' & '.join([r'\texttt{' + ent['current_path'].split('/')[-1].replace('_', r'\_') + '}',
                             r'\texttt{' + _short(ent['locked_sha256']) + '}',
                             r'\texttt{' + _short(ent['before_renaming_sha256']) + '}',
                             r'\texttt{' + _short(ent['current_sha256']) + '}',
                             _esc(ent['change'])]) + r' \\')
    L += [r'\bottomrule', r'\end{tabular}', r'}', r'\end{adjustbox}']
    Path(path).write_text('\n'.join(L) + '\n')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root', type=Path, default=ROOT)
    ap.add_argument('--out', type=Path, default=None)
    ap.add_argument('--tex', type=Path, default=None)
    a = ap.parse_args()
    report = evaluate(a.root)
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(report, indent=1) + '\n')
    if a.tex:
        write_tex(report, a.tex)
    for ver, v in report['versions'].items():
        print(ver, v['locked_entries'], v['changed_before_renaming'],
              v['changed_after_renaming_only'], v['current_mismatch_with_lock'], v['rule_changes'])


if __name__ == '__main__':
    main()
