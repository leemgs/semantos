#!/usr/bin/env python3
"""Rule-ablation ladder for the claim labels and the deterministic gate.

The v2 blind review (W3/Q3) notes that 19 of the 41 primary misstatements are
overstatements under a declared rule (13 "consistently/all" quantifiers and 6
"significantly" claims), and asks how the misstatement rate, gate performance
and judge acceptance move when that class is dropped or relaxed.  This module
recomputes every rung from the committed label sheets, records and gate
modules only -- no new model call, no new label, no human reading.

Three ladders are reported:

A. The 97 audited claims, relabelled by rule rung: primary author-verified
   (41/97), drop the 13 quantifier overstatements (equivalently accept
   "lowest in 8 of 10 blocks" as not overstated), drop the 6 significance
   overstatements, drop both, the three blind non-author annotators (37, 38,
   35) and their majority (36).  For every rung: misstatement rate with a
   Wilson interval, exact two-sided McNemar against the primary labels, and
   the frozen literal gate applied to the 97 claim fragments (TP/FP/FN/TN,
   precision, recall, F1, accuracy, kappa with Wilson intervals).

B. The 60-item blind explanation sample, under gate rule variants: the frozen
   gate, the universal-quantifier tolerance relaxed by 1-3 blocks (tol 2 =
   accept lowest in 8 of 10 blocks), dropping the quantifier rule, dropping
   the significance rule, dropping both, and the automatic proxy.  Every
   variant is scored against the same 30 blind human positives (TP/FP/FN/TN,
   precision, recall, F1, accuracy, kappa, Wilson intervals, exact McNemar
   against the frozen gate).

C. The 27 SQLite Task B items (independent non-author blind labels) under the
   same gate variants.

For every rung the eight off-the-shelf entailment judges (claim and sentence
hypotheses) are rescored: per-judge acceptance of misstated claims, min /
median / mean / max, union-of-judges acceptance, majority (>=5 of 8 and >=4
of 8) and balanced accuracy.

Writes results/rule-ablation/summary.json and paper/rule-ablation.tex.
"""
import argparse
import csv
import json
import math
import statistics
from pathlib import Path

from scipy.stats import binomtest

import disagreement_audit as da
import gate_paraphrase_audit as gpa
import gate_stress_audit as gsa

HERE = Path(__file__).resolve().parent
RES = HERE / 'results'
PAPER = HERE.parent.parent / 'paper'

MISSTATED = {'wrong', 'wrong attribution', 'wrong unit', 'overstated'}
CLAIM_COND = 'claim'
SENT_COND = 'sentence'


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return [0.0, 0.0]
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [round(max(0.0, c - h), 4), round(min(1.0, c + h), 4)]


def mcnemar_exact(b, c):
    """Exact two-sided McNemar p for discordant counts b and c."""
    n = b + c
    if n == 0:
        return 1.0
    return round(float(min(1.0, 2 * sum(math.comb(n, k) for k in range(0, min(b, c) + 1)) / 2 ** n)), 6)


def kappa(truth, pred):
    n = len(truth)
    if n == 0:
        return None
    a = sum(t == p for t, p in zip(truth, pred)) / n
    p1 = sum(truth) / n
    q1 = sum(pred) / n
    pe = p1 * q1 + (1 - p1) * (1 - q1)
    if pe == 1:
        return 1.0
    return (a - pe) / (1 - pe)


def conf_metrics(truth, pred):
    tp = sum(bool(t) and bool(p) for t, p in zip(truth, pred))
    fp = sum((not t) and bool(p) for t, p in zip(truth, pred))
    fn = sum(bool(t) and not bool(p) for t, p in zip(truth, pred))
    tn = sum((not t) and not bool(p) for t, p in zip(truth, pred))
    n = len(truth)
    prec = tp / (tp + fp) if tp + fp else None
    rec = tp / (tp + fn) if tp + fn else None
    f1 = 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else None
    acc = (tp + tn) / n if n else None
    return {
        'n': n, 'tp': tp, 'fp': fp, 'fn': fn, 'tn': tn,
        'precision': round(prec, 4) if prec is not None else None,
        'recall': round(rec, 4) if rec is not None else None,
        'fpr': round(fp / (fp + tn), 4) if fp + tn else None,
        'f1': round(f1, 4) if f1 is not None else None,
        'accuracy': round(acc, 4) if acc is not None else None,
        'kappa': round(kappa(truth, pred), 4),
        'precision_wilson': wilson(tp, tp + fp) if tp + fp else None,
        'recall_wilson': wilson(tp, tp + fn) if tp + fn else None,
        'accuracy_wilson': wilson(tp + tn, n),
    }


def paired_compare(base_pred, new_pred):
    """Exact McNemar between two binary predictions on the same items."""
    b = sum(bool(n) and not bool(o) for o, n in zip(base_pred, new_pred))
    c = sum((not n) and bool(o) for o, n in zip(base_pred, new_pred))
    return {'base_only': b, 'new_only': c, 'mcnemar_exact_two_sided_p': mcnemar_exact(b, c)}


# ---------------------------------------------------------------------------
# A. 97-claim rule rungs
# ---------------------------------------------------------------------------
def overstatement_classes(claims):
    """Split the 19 overstated claims into quantifier and significance classes."""
    quant, sig = [], []
    for i, c in enumerate(claims):
        if c['verdict'] != 'overstated':
            continue
        t = c['claim'].lower()
        if 'significan' in t:
            sig.append(i)
        elif 'consistently' in t or ' all' in t or t.endswith('all'):
            quant.append(i)
        else:
            raise RuntimeError(f'unclassified overstated claim {i}: {c["claim"]}')
    if len(quant) != 13 or len(sig) != 6:
        raise RuntimeError(f'expected 13 quantifier and 6 significance overstatements, got {len(quant)}/{len(sig)}')
    return quant, sig


def judge_stats(items, labels_by_id, judges_meta):
    """Per-condition judge acceptance and balanced accuracy for one label rung."""
    out = {}
    pos = [it for it in items if labels_by_id[it['id']]]
    for cond in (CLAIM_COND, SENT_COND):
        keys = [f"{j['label']} | {cond}" for j in judges_meta]
        neg = [it for it in items if not labels_by_id[it['id']]]
        per = {}
        for j, key in zip(judges_meta, keys):
            acc_pos = sum(bool(it['judges'][key]['supported']) for it in pos)
            acc_neg = sum(bool(it['judges'][key]['supported']) for it in neg)
            tpr_correct = acc_neg / len(neg) if neg else 0.0
            fpr_misstated = acc_pos / len(pos) if pos else 0.0
            per[j['label']] = {
                'accepted_misstated': acc_pos, 'misstated': len(pos),
                'accepted_correct': acc_neg, 'correct': len(neg),
                # same orientation as Table 15: sensitivity on correct claims, specificity on misstated claims
                'ba': round(0.5 * (tpr_correct + (1 - fpr_misstated)), 4),
            }
        acc = [v['accepted_misstated'] for v in per.values()]
        # union over the eight judges: any judge accepts the (misstated) claim
        union = sum(any(bool(it['judges'][k]['supported']) for k in keys) for it in pos)
        # per-item judge votes: majority of the 8 judges
        votes = [sum(bool(it['judges'][k]['supported']) for k in keys) for it in pos]
        maj5 = sum(v >= 5 for v in votes)
        maj4 = sum(v >= 4 for v in votes)
        bas = [v['ba'] for v in per.values()]
        out[cond] = {
            'per_judge_accepted_misstated': {k: per[k]['accepted_misstated'] for k in per},
            'per_judge_ba': {k: per[k]['ba'] for k in per},
            'min': min(acc), 'median': statistics.median(acc), 'mean': round(statistics.mean(acc), 2),
            'max': max(acc),
            'union_accept_misstated': union,
            'union_rate': round(union / len(pos), 4) if pos else None,
            'majority_ge5_accept_misstated': maj5,
            'majority_ge4_accept_misstated': maj4,
            'ba_min': min(bas), 'ba_max': max(bas),
            'n_misstated_items': len(pos), 'n_correct_items': len(neg),
        }
    both = sum(any(bool(it['judges'][f"{j['label']} | {c}"]['supported'])
                   for j in judges_meta for c in (CLAIM_COND, SENT_COND)) for it in pos)
    out['union_both_conditions'] = {
        'accept_misstated': both, 'n_misstated': len(pos),
        'rate': round(both / len(pos), 4) if pos else None,
    }
    return out


def ladder_claims(results=RES, paper=PAPER):
    claims, verified, sheet_labels = da.load_panel(results, paper)
    quant, sig = overstatement_classes(claims)
    ids_quant = set(quant)
    ids_sig = set(sig)

    # frozen literal gate on the 97 claim fragments (same call as gate_paraphrase_audit)
    claim_eval = gpa.evaluate_claims(None, 0.0)
    gate_rows = claim_eval['rows']
    if [r['id'] for r in gate_rows] != [str(i) for i in range(97)]:
        gate_rows = sorted(gate_rows, key=lambda r: int(r['id']))
    gate_flag = [bool(r['strict']) for r in gate_rows]
    if sum(gate_flag) != 39:
        raise RuntimeError(f'expected 39 gate flags on the 97 claims, got {sum(gate_flag)}')

    # entailment-judge items (93: the four unsupported priors are excluded)
    ej = json.loads((results / 'model-audit-summary' / 'entailment-judge.json').read_text())
    judges_meta = ej['judges']
    items = ej['items']

    primary_verdicts = [c['verdict'] for c in claims]

    def verdicts_without(drop_ids):
        return ['correct' if i in drop_ids else v for i, v in enumerate(primary_verdicts)]

    rungs = {
        'primary': (primary_verdicts, 'author-verified labels (41/97)'),
        'drop_quantifier': (verdicts_without(ids_quant),
                            'drop the 13 "consistently/all" overstatements (= accept lowest in 8 of 10 blocks)'),
        'drop_significance': (verdicts_without(ids_sig),
                              'drop the 6 "significantly" overstatements'),
        'drop_both': (verdicts_without(ids_quant | ids_sig),
                      'drop both overstatement classes'),
    }
    for name in ('annotator1', 'annotator2', 'annotator3'):
        rungs[name] = (sheet_labels[name], f'blind non-author {name}')
    majority = [('overstated' if sum(da.binary_label(sheet_labels[n][i]) for n in sheet_labels) >= 2 else 'correct')
                for i in range(97)]
    rungs['majority_non_author'] = (majority, 'majority of the three blind non-author annotators (36/97)')

    out = {}
    base_bin = [v in MISSTATED for v in primary_verdicts]
    for name, (verdicts, note) in rungs.items():
        truth = [v in MISSTATED for v in verdicts]
        labels_by_id = {it['id']: bool(truth[it['id']]) for it in items}
        m = conf_metrics(truth, gate_flag)
        entry = {
            'note': note,
            'n': 97,
            'misstated': sum(truth),
            'rate': round(sum(truth) / 97, 4),
            'rate_wilson95': wilson(sum(truth), 97),
            'vs_primary': paired_compare(base_bin, truth) if name != 'primary' else
                          {'base_only': 0, 'new_only': 0, 'mcnemar_exact_two_sided_p': 1.0},
            'gate_on_claim_fragments': m,
            'judges': judge_stats(items, labels_by_id, judges_meta),
        }
        out[name] = entry
    return out, {'quantifier_ids': quant, 'significance_ids': sig}


# ---------------------------------------------------------------------------
# B/C. Blind explanation sets under gate rule variants
# ---------------------------------------------------------------------------
def gate_variant_preds(items, tol=2):
    """Return {variant: [pred]} for one item list (truth in it['truth'])."""
    def has_rule(it, rule):
        return any(f['rule'] == rule for f in it['flags'])

    def keep_flag(it, f, relax):
        if relax is not None and f['rule'] == 'quantifier_overstatement' \
                and f.get('wins') is not None and f.get('blocks') \
                and f['wins'] >= f['blocks'] - relax:
            return False
        return True

    variants = {}
    variants['gate_primary'] = [bool(it['flagged']) for it in items]
    for r in (1, 2, 3):
        variants[f'relax_quantifier_tol{r}'] = [
            any(keep_flag(it, f, r) for f in it['flags']) for it in items]
    variants['drop_quantifier'] = [
        any(f['rule'] != 'quantifier_overstatement' for f in it['flags']) for it in items]
    variants['drop_significance'] = [
        any(f['rule'] != 'significance_claim' for f in it['flags']) for it in items]
    variants['drop_both'] = [
        any(f['rule'] not in ('quantifier_overstatement', 'significance_claim') for f in it['flags'])
        for it in items]
    variants['proxy'] = [bool(it['proxy']) for it in items]
    return variants


def ladder_blind(items):
    truth = [it['truth'] for it in items]
    preds = gate_variant_preds(items)
    base = preds['gate_primary']
    out = {}
    for name, pred in preds.items():
        m = conf_metrics(truth, pred)
        if name != 'gate_primary':
            m.update(paired_compare(base, pred))
        out[name] = m
    return out


def evaluate(res=RES, paper=PAPER):
    res, paper = Path(res), Path(paper)
    ladder_a, classes = ladder_claims(res, paper)
    blind = gsa._blind60_items(res, paper)
    taskb = gsa._taskb_items(res, paper)
    ladder_b = ladder_blind(blind)
    ladder_c = ladder_blind(taskb)

    # sanity anchors against the paper's committed numbers
    if ladder_b['gate_primary']['tp'] != 30 or ladder_b['gate_primary']['fp'] != 3:
        raise RuntimeError('blind-60 gate confusion differs from the committed 30/3/0/27')
    if ladder_b['relax_quantifier_tol2']['tp'] != 25 or ladder_b['relax_quantifier_tol2']['fp'] != 0:
        raise RuntimeError('blind-60 tol2 relaxation differs from the committed 25/0')

    return {
        'scope': 'committed label sheets, records and gate modules only; no new call, label or human reading',
        'overstatement_classes': {
            'n_overstated': 19, 'quantifier': len(classes['quantifier_ids']),
            'significance': len(classes['significance_ids']),
            'quantifier_ids': classes['quantifier_ids'], 'significance_ids': classes['significance_ids'],
            'rule': 'overstated claims whose text contains "significan" are significance claims; '
                    'the rest ("consistently"/"all") are quantifier claims (their checks read "lowest in 8 of 10 retrieval blocks")',
        },
        'ladder_claims97': ladder_a,
        'ladder_blind60': ladder_b,
        'ladder_taskb27': ladder_c,
    }


def _pct(x):
    return '--' if x is None else f'{100 * x:.1f}'


def write_tex(out, path):
    L = []
    # ---- Panel A: 97 claims ----
    L.append('\\begin{adjustbox}{max width=\\textwidth}')
    L.append('{\\scriptsize\\setlength{\\tabcolsep}{2pt}')
    L.append('\\begin{tabular}{@{}lrrrrrrrr@{}}')
    L.append('\\toprule')
    L.append('Label rung (97 claims) & Misst. & Rate\\% & WP & Gate TP/FP/FN & PPV & Rec. & $F_1$ & $\\kappa$ \\\\')
    L.append('\\midrule')
    names = [('primary', 'Primary (author-verified)'),
             ('drop_quantifier', 'Drop quantifier (8/10 ok)'),
             ('drop_significance', 'Drop significance'),
             ('drop_both', 'Drop both'),
             ('majority_non_author', 'Non-author majority'),
             ('annotator1', 'Blind annotator 1'),
             ('annotator2', 'Blind annotator 2'),
             ('annotator3', 'Blind annotator 3')]
    for key, lab in names:
        e = out['ladder_claims97'][key]
        g = e['gate_on_claim_fragments']
        L.append(f"{lab} & {e['misstated']} & {100 * e['rate']:.1f} & "
                 f"[{100 * e['rate_wilson95'][0]:.1f},{100 * e['rate_wilson95'][1]:.1f}] & "
                 f"{g['tp']}/{g['fp']}/{g['fn']} & {_pct(g['precision'])} & {_pct(g['recall'])} & "
                 f"{_pct(g['f1'])} & {g['kappa']:.2f} \\\\")
    L.append('\\bottomrule')
    L.append('\\end{tabular}')
    L.append('}')
    L.append('\\end{adjustbox}')
    L.append('\\par\\vspace{3pt}')
    L.append('\\begin{adjustbox}{max width=\\textwidth}')
    L.append('{\\scriptsize\\setlength{\\tabcolsep}{2pt}')
    # ---- Panel B: blind 60 (rule variants) ----
    L.append('\\begin{tabular}{@{}lrrrrrrrr@{}}')
    L.append('\\toprule')
    L.append('Blind 60 rule variant (30 LLM-checked pos.) & TP/FP/FN/TN & PPV & Rec. & $F_1$ & $\\kappa$ & $\\Delta$TP & $\\Delta$FP & McNemar $p$ \\\\')
    L.append('\\midrule')
    bn = [('gate_primary', 'Frozen gate'), ('relax_quantifier_tol2', 'Quantifier tol 2 (8/10)'),
          ('drop_quantifier', 'Drop quantifier rule'), ('drop_significance', 'Drop significance rule'),
          ('drop_both', 'Drop both rules'), ('proxy', 'Automatic proxy')]
    for key, lab in bn:
        e = out['ladder_blind60'][key]
        dtp = e['tp'] - out['ladder_blind60']['gate_primary']['tp']
        dfp = e['fp'] - out['ladder_blind60']['gate_primary']['fp']
        p = e.get('mcnemar_exact_two_sided_p')
        L.append(f"{lab} & {e['tp']}/{e['fp']}/{e['fn']}/{e['tn']} & {_pct(e['precision'])} & "
                 f"{_pct(e['recall'])} & {_pct(e['f1'])} & {e['kappa']:.2f} & {dtp:+d} & {dfp:+d} & "
                 f"{'--' if p is None else (f'{p:.3g}')} \\\\")
    L.append('\\bottomrule')
    L.append('\\end{tabular}')
    L.append('}')
    L.append('\\end{adjustbox}')
    L.append('\\par\\vspace{3pt}')
    L.append('\\begin{adjustbox}{max width=\\textwidth}')
    L.append('{\\scriptsize\\setlength{\\tabcolsep}{2pt}')
    # ---- Panel C: Task B ----
    L.append('\\begin{tabular}{@{}lrrrrrr@{}}')
    L.append('\\toprule')
    L.append('Task B 27 rule variant (14 human pos.) & TP/FP/FN/TN & PPV & Rec. & $F_1$ & $\\kappa$ & McNemar $p$ \\\\')
    L.append('\\midrule')
    for key, lab in bn:
        e = out['ladder_taskb27'][key]
        p = e.get('mcnemar_exact_two_sided_p')
        L.append(f"{lab} & {e['tp']}/{e['fp']}/{e['fn']}/{e['tn']} & {_pct(e['precision'])} & "
                 f"{_pct(e['recall'])} & {_pct(e['f1'])} & {e['kappa']:.2f} & "
                 f"{'--' if p is None else (f'{p:.3g}')} \\\\")
    L.append('\\bottomrule')
    L.append('\\end{tabular}')
    L.append('}')
    L.append('\\end{adjustbox}')
    L.append('\\par\\vspace{3pt}')
    L.append('\\begin{adjustbox}{max width=\\textwidth}')
    L.append('{\\scriptsize\\setlength{\\tabcolsep}{2pt}')
    # ---- Panel D: judges per label rung ----
    L.append('\\begin{tabular}{@{}lrrrrrr@{}}')
    L.append('\\toprule')
    L.append('Label rung & Misst. & Union (claim) & Union (both) & Per-judge min/med/max & BA range & Maj $\\ge5$ \\\\')
    L.append('\\midrule')
    for key, lab in names:
        e = out['ladder_claims97'][key]
        jc = e['judges']['claim']
        jb = e['judges']['union_both_conditions']
        L.append(f"{lab} & {e['misstated']} & {jc['union_accept_misstated']} & {jb['accept_misstated']} & "
                 f"{jc['min']}/{jc['median']:.0f}/{jc['max']} & {jc['ba_min']:.2f}--{jc['ba_max']:.2f} & "
                 f"{jc['majority_ge5_accept_misstated']} \\\\")
    L.append('\\bottomrule')
    L.append('\\end{tabular}')
    L.append('}')
    L.append('\\end{adjustbox}')
    Path(path).write_text('\n'.join(L) + '\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=str(RES / 'rule-ablation'))
    ap.add_argument('--tex', default=str(PAPER / 'rule-ablation.tex'))
    args = ap.parse_args()
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    res = evaluate()
    (out_dir / 'summary.json').write_text(json.dumps(res, indent=1) + '\n')
    write_tex(res, args.tex)
    for k, e in res['ladder_claims97'].items():
        g = e['gate_on_claim_fragments']
        jc = e['judges'][CLAIM_COND]
        print(f"{k}: misstated={e['misstated']} rate={e['rate']:.3f} gate={g['tp']}/{g['fp']}/{g['fn']}/{g['tn']} "
              f"ppv={g['precision']} rec={g['recall']} kappa={g['kappa']} judge_union={jc['union_accept_misstated']} "
              f"range={jc['min']}-{jc['max']} mean={jc['mean']} med={jc['median']} maj5={jc['majority_ge5_accept_misstated']}")
    print('blind60:', {k: (v['tp'], v['fp'], v['fn'], v['tn'], round(v['kappa'], 3)) for k, v in res['ladder_blind60'].items()})
    print('taskb27:', {k: (v['tp'], v['fp'], v['fn'], v['tn'], round(v['kappa'], 3)) for k, v in res['ladder_taskb27'].items()})


if __name__ == '__main__':
    main()
