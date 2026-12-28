#!/usr/bin/env python3
"""Out-of-sample and cross-domain evaluation of the frozen verifier gate.

The gate in verifier_gate.py was written against the claim taxonomy and the 60
blind-labelled variant explanations.  This script scores the same, unmodified
rule module on data that were not part of that validation:

1. SQLite Task B (27 full explanations, independent blind annotator; labels in
   paper/annotation-round3/taskB-sqlite.csv, joined to results/domain-sqlite).
   This is a different domain and a third-party annotation sheet, so it gives
   an accuracy estimate with human labels outside the 60-item blind sheet.
2. Kernel instances I1 4 ms, I2 relabel and I3 session (90 valid answers from
   results/evidence-instances): different evidence values, a label permutation
   and a separate measurement session, never used in the gate's 330 variants.
3. SQLite prose evidence from eight additional hosted models
   (results/text-evidence-models, 139 valid answers) and three control
   conditions (results/text-evidence-controls, 86 valid answers).
4. The assigned-decision template (results/assigned-choice, 89 valid answers):
   the operator fixes the decision and the model explains it.

Only saved records are read; no model is called.  For every set the script
reports the gate operating point (pass, flag, repaired clean after re-check,
blocked, abstain on an incomplete rationale, one-sided citation repaired,
decision changed) and, where human labels exist, agreement and Cohen's kappa.

    python3 verifier_gate_heldout.py evaluate \
        --out results/verifier-gate-heldout --tex ../../paper/gate-heldout.tex
"""
import argparse
import collections
import csv
import json
from pathlib import Path

import verifier_gate as vg
import assigned_choice as ac

HERE = Path(__file__).resolve().parent
RES = HERE / 'results'
PAPER = HERE.parent.parent / 'paper'


def _kappa_summary(truth, pred):
    return vg._agreement_kappa(truth, pred)


def _ctx_answer(r):
    ctx = json.loads(r['prompt'])
    return r['answer'], ctx.get('evidence', []), ctx.get('allowed_configs', [])


def _operate(records, context_fn=None):
    """Run the frozen gate over valid saved answers of one dataset."""
    stats = collections.Counter({k: 0 for k in ('invalid', 'n', 'flagged', 'passed', 'repaired_clean', 'blocked',
                                                 'abstain_incomplete', 'coverage_flagged', 'coverage_repaired',
                                                 'decision_unchanged')})
    rules = collections.Counter()
    per_cond = collections.defaultdict(collections.Counter)
    per_model = collections.defaultdict(collections.Counter)
    items = []
    for r in records:
        cond = r.get('variant') or r.get('condition') or r.get('instance') or 'main'
        model = r.get('model', '?')
        if r.get('status') != 'valid' or not isinstance(r.get('answer'), dict):
            stats['invalid'] += 1
            per_cond[cond]['invalid'] += 1
            continue
        if context_fn is not None:
            ev, allowed = context_fn(r)
        else:
            ans0, ev, allowed = _ctx_answer(r)
        ans = r['answer']
        g = vg.gate_answer(ans, ev, allowed)
        stats['n'] += 1
        per_cond[cond]['n'] += 1
        per_model[model]['n'] += 1
        if g['flags']:
            stats['flagged'] += 1
            per_cond[cond]['flagged'] += 1
            per_model[model]['flagged'] += 1
            if not g['remaining']:
                stats['repaired_clean'] += 1
                per_cond[cond]['repaired_clean'] += 1
            else:
                stats['blocked'] += 1
                per_cond[cond]['blocked'] += 1
            for x in g['flagged_rules']:
                rules[x] += 1
        else:
            stats['passed'] += 1
            per_cond[cond]['passed'] += 1
            per_model[model]['passed'] += 1
        if g['incomplete']:
            stats['abstain_incomplete'] += 1
            per_cond[cond]['abstain_incomplete'] += 1
        if g['coverage']:
            stats['coverage_flagged'] += 1
            if g['coverage_after'] is None:
                stats['coverage_repaired'] += 1
            per_cond[cond]['coverage_flagged'] += 1
        if g['repaired_answer']['config'] == ans['config']:
            stats['decision_unchanged'] += 1
        items.append({'model': model, 'condition': cond, 'flagged': bool(g['flags']),
                      'rules': g['flagged_rules'], 'incomplete': bool(g['incomplete']),
                      'clean_after_repair': bool(g['flags']) and not g['remaining'],
                      'blocked': bool(g['remaining']), 'coverage': bool(g['coverage']),
                      'decision_unchanged': g['repaired_answer']['config'] == ans['config']})
    out = dict(stats)
    out['rules'] = dict(rules)
    out['by_condition'] = {k: dict(v) for k, v in sorted(per_cond.items())}
    out['by_model'] = {k: dict(v) for k, v in sorted(per_model.items())}
    out['items'] = items
    return out


def evaluate_taskb(results, paper):
    """SQLite Task B: 27 full answers with an independent blind annotator's labels."""
    rows = list(csv.DictReader((Path(paper) / 'annotation-round3/taskB-sqlite.csv').open(encoding='utf-8')))
    key = {x['id']: x for x in json.loads((Path(paper) / 'annotation-round3/taskB-key.json').read_text())}
    recs = [json.loads(x) for x in (Path(results) / 'domain-sqlite/records.jsonl').read_text().splitlines() if x.strip()]
    idx = {}
    for r in recs:
        if r.get('status') == 'valid' and isinstance(r.get('answer'), dict):
            idx[(r['model'], str(r['seed']), r.get('variant'))] = r
    # automatic proxy flags on the same explanations (for a baseline comparison)
    rev = list(csv.DictReader((Path(results) / 'domain-sqlite/explanations-for-review.csv').open(encoding='utf-8')))
    revmap = {(r['model'], r['seed']): r for r in rev}
    truth, pred, proxy_pred = [], [], []
    items = []
    stats = collections.Counter({k: 0 for k in ('n', 'human_positive', 'flagged', 'passed', 'repaired_clean',
                                                 'blocked', 'abstain_incomplete', 'coverage_flagged', 'coverage_repaired',
                                                 'decision_unchanged', 'training_table_subset', 'training_table_flagged')})
    rules = collections.Counter()
    for row in rows:
        k = key[row['id']]
        r = idx[(k['model'], str(k['seed']), 'full')]
        ans, ev, allowed = _ctx_answer(r)
        g = vg.gate_answer(ans, ev, allowed)
        human = row['contains_misstatement'].strip().lower() == 'yes'
        flagged = bool(g['flags'])
        truth.append(human)
        pred.append(flagged)
        rv = revmap[(k['model'], str(k['seed']))]
        proxy_pred.append(rv['overstated_proxy'] == 'True' or rv['range_errors'] != '[]'
                          or rv['unsupported_numbers'] != '[]')
        stats['n'] += 1
        stats['human_positive'] += human
        if flagged:
            stats['flagged'] += 1
            for x in g['flagged_rules']:
                rules[x] += 1
            if not g['remaining']:
                stats['repaired_clean'] += 1
            else:
                stats['blocked'] += 1
        else:
            stats['passed'] += 1
        if g['incomplete']:
            stats['abstain_incomplete'] += 1
        if g['coverage']:
            stats['coverage_flagged'] += 1
            if g['coverage_after'] is None:
                stats['coverage_repaired'] += 1
        if g['repaired_answer']['config'] == ans['config']:
            stats['decision_unchanged'] += 1
        if row['misreports_training_table'].strip().lower() == 'yes':
            stats['training_table_subset'] += 1
            stats['training_table_flagged'] += flagged
        items.append({'id': row['id'], 'model': k['model'], 'seed': k['seed'],
                      'human': human, 'gate': flagged, 'rules': g['flagged_rules'],
                      'incomplete': bool(g['incomplete']), 'clean_after_repair': flagged and not g['remaining'],
                      'blocked': bool(g['remaining']), 'coverage': bool(g['coverage']),
                      'training_table_misreport': row['misreports_training_table'].strip().lower() == 'yes',
                      'gate_detail': [{'rule': f['rule'], 'span': f['span'], 'detail': f['detail']}
                                      for f in g['flags']]})
    complete = [x for x in items if not x['incomplete']]
    incomplete = [x for x in items if x['incomplete']]
    res = dict(stats)
    res['rules'] = dict(rules)
    res['gate'] = _kappa_summary(truth, pred)
    res['proxy'] = _kappa_summary(truth, proxy_pred)
    res['by_completeness'] = {
        'complete': _kappa_summary([x['human'] for x in complete], [x['gate'] for x in complete]),
        'incomplete_abstain': _kappa_summary([x['human'] for x in incomplete], [x['gate'] for x in incomplete]),
    }
    # describe the conflict regime of this task from the frozen evidence
    first = None
    for r in recs:
        if r.get('status') == 'valid' and isinstance(r.get('answer'), dict):
            first = r
            break
    if first is not None:
        _, ev, allowed = _ctx_answer(first)
        f = vg.Facts(ev, allowed)
        tmin = min(f.table, key=f.table.get) if f.table else None
        res['conflict_regime'] = {
            'training_table_min': tmin, 'training_table_min_us': f.table.get(tmin) if tmin else None,
            'retrieval_block_wins': dict(f.block_wins),
            'retrieval_min_config': max(f.block_wins, key=f.block_wins.get) if f.block_wins else None,
        }
    res['items'] = items
    return res


def evaluate(results=RES, paper=PAPER):
    results, paper = Path(results), Path(paper)
    out = {}

    taskb = evaluate_taskb(results, paper)
    out['sqlite_taskb'] = taskb

    def load(name):
        return [json.loads(x) for x in (results / name / 'records.jsonl').read_text().splitlines() if x.strip()]

    out['kernel_instances'] = _operate(load('evidence-instances'))
    out['text_matrix_added_hosts'] = _operate(load('text-evidence-models'))
    out['text_controls'] = _operate(load('text-evidence-controls'))
    actx = ac.context()
    out['assigned_decision'] = _operate(load('assigned-choice'),
                                        context_fn=lambda r: (actx['evidence'], actx['allowed_configs']))

    unlabeled = ['kernel_instances', 'text_matrix_added_hosts', 'text_controls', 'assigned_decision']
    tot = collections.Counter()
    for k in unlabeled + ['sqlite_taskb']:
        s = out[k]
        for f in ('n', 'flagged', 'passed', 'repaired_clean', 'blocked', 'abstain_incomplete',
                  'coverage_flagged', 'coverage_repaired', 'decision_unchanged'):
            tot[f] += s.get(f, 0)
    out['heldout_total'] = dict(tot)
    out['unlabeled_total'] = {f: sum(out[k].get(f, 0) for k in unlabeled)
                              for f in ('n', 'flagged', 'passed', 'repaired_clean', 'blocked',
                                        'abstain_incomplete', 'coverage_flagged', 'coverage_repaired',
                                        'decision_unchanged')}
    return out


def write_tex(res, path):
    def row(label, s, agree='--'):
        n = s.get('n', 0)
        return (f"{label} & {n} & {s.get('flagged', 0)} & {s.get('repaired_clean', 0)} & "
                f"{s.get('blocked', 0)} & {s.get('abstain_incomplete', 0)} & {agree} \\\\")

    tb = res['sqlite_taskb']
    g = tb['gate']
    ct = g.get('confusion', {})
    agree_count = ct.get('tp', 0) + ct.get('tn', 0)
    agree = (f"{g['agreement']*100:.1f}\\% ({agree_count}/{g['n']}, "
             f"$\\kappa={g['kappa']:.2f}$)")
    lines = [
        r'\begin{tabular}{@{}lrrrrrr@{}}',
        r'\toprule',
        r'\textbf{Held-out set} & $n$ & Flagged & Repaired & Blocked & Abstain & Human agr. \\',
        r'\midrule',
        row('SQLite Task B (independent blind labels)', tb, agree),
        row(r'Kernel instances: 4\,ms, relabel, session', res['kernel_instances']),
        row('SQLite prose, 8 added hosts', res['text_matrix_added_hosts']),
        row('SQLite controls (irrelevant / single axis)', res['text_controls']),
        row('Assigned-decision template', res['assigned_decision']),
        r'\midrule',
        row('Held-out total (27 labelled + 404 unlabelled)', res['heldout_total']),
        r'\bottomrule',
        r'\end{tabular}',
    ]
    Path(path).write_text('\n'.join(lines) + '\n')


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    e = sub.add_parser('evaluate')
    e.add_argument('--out', type=Path, default=HERE / 'results/verifier-gate-heldout')
    e.add_argument('--tex', type=Path, default=None)
    e.add_argument('--results', type=Path, default=RES)
    e.add_argument('--paper', type=Path, default=PAPER)
    a = ap.parse_args()
    res = evaluate(a.results, a.paper)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / 'summary.json').write_text(json.dumps(res, indent=2) + '\n')
    if a.tex:
        write_tex(res, a.tex)
    for k in ['sqlite_taskb', 'kernel_instances', 'text_matrix_added_hosts', 'text_controls',
              'assigned_decision', 'heldout_total']:
        s = res[k]
        print(k, {f: s.get(f) for f in ('n', 'flagged', 'repaired_clean', 'blocked', 'abstain_incomplete',
                                        'coverage_flagged', 'coverage_repaired', 'decision_unchanged')})
        if 'gate' in s:
            print('  gate', s['gate'], 'proxy', s['proxy'])
            print('  completeness', s['by_completeness'])
            print('  training-table subset', s.get('training_table_subset'), 'flagged', s.get('training_table_flagged'))
        print('  rules', s.get('rules'))


if __name__ == '__main__':
    main()
