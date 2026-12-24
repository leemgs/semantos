#!/usr/bin/env python3
"""Surface-perturbation robustness of the 432-statement grammar benchmark, and
the concrete anatomy of the gate-vs-reread disagreement.

The v2 blind review (W4/Q4) asks for leave-one-template-out and surface
perturbation robustness tests on the constructed benchmark, and for a concrete
explanation of the author re-reading's Y/N/Y labels on byte-identical items.

Everything here is deterministic and uses only the committed benchmark
builders, frozen gate modules and released blind sheets -- no model call, no
new label, no human reading.

A. Surface perturbations.  Ten label-preserving surface rewrites of every
   benchmark statement (case, unit aliases us/microseconds/ms and the Greek
   mu, P95 case and the word form, whitespace, configuration->setting synonym,
   semicolon for the sentence break, a leading discourse marker, and removing
   the terminal period) are scored with the frozen literal gate, the
   structural layer (theta=0) and the two-tier router (theta=0.5).  Report
   TP/FP/FN/TN, TPR, FPR, kappa and abstentions per perturbation and how many
   statement verdicts differ from the identity baseline.

B. Nested validation.  The leave-one-source-out (6 folds) and
   leave-one-template-out (27 folds) results of gate_paraphrase_audit.py are
   restated from the committed summary: the chosen threshold per fold and the
   pooled out-of-fold confusion.

C. Duplicate groups and the re-reading.  The two groups of three
   byte-identical SQLite Task B explanations that the author re-reading
   labelled Y/N/Y and N/Y/N are listed with the rater's own notes, the first
   (independent non-author) labels and the frozen gate verdicts.  Both notes
   read "Same as S02" / "Same as S24", so the recorded label contradicts the
   rater's own note; aligning the duplicates to the anchor leaves agreement
   with the first reading and kappa unchanged.  The gate's 10 disagreements
   with the second reading are decomposed: 9 fall on the 9 items where the two
   human readings already disagree (the gate follows the first), and one
   (B55/S27) is a superlative flag on an item both readings pass.

Writes results/structural-robustness/summary.json and
paper/structural-robustness.tex.
"""
import argparse
import collections
import csv
import json
import re
from pathlib import Path

import gate_paraphrase_audit as gpa
import gate_stress_audit as gsa
import paraphrase_gate as pg
import verifier_gate as vg
from disagreement_audit import cohen_kappa as _ck


def cohen_kappa(a, b):
    return _ck(a, b)[1]

HERE = Path(__file__).resolve().parent
RES = HERE / 'results'
PAPER = HERE.parent.parent / 'paper'

PERTURBATIONS = [
    ('identity', 'original statement'),
    ('lowercase', 'all lower case'),
    ('unit_micro', 'us -> mu-s symbol'),
    ('unit_words', 'us -> microseconds; milliseconds -> ms'),
    ('greek_mu', 'us -> Greek mu'),
    ('p95_case', 'P95 -> p95'),
    ('p95_word', 'P95 -> 95th percentile'),
    ('whitespace', 'collapse runs of whitespace + trailing space'),
    ('config_synonym', 'configuration -> setting'),
    ('semicolon', 'full stop between sentences -> semicolon'),
    ('discourse_prefix', 'leading "Overall, "'),
    ('no_terminal_period', 'remove the final full stop'),
]


def perturb(name, t):
    if name == 'identity':
        return t
    if name == 'lowercase':
        return t.lower()
    if name == 'unit_micro':
        return re.sub(r'\bus\b', '\u00b5s', t)
    if name == 'unit_words':
        return re.sub(r'\bmilliseconds\b', 'ms', re.sub(r'\bus\b', 'microseconds', t))
    if name == 'greek_mu':
        return re.sub(r'\bus\b', '\u03bcs', t)
    if name == 'p95_case':
        return t.replace('P95', 'p95')
    if name == 'p95_word':
        return re.sub(r'\bP95\b', '95th percentile', t)
    if name == 'whitespace':
        return re.sub(r'\s+', ' ', t).strip() + ' '
    if name == 'config_synonym':
        return re.sub(r'\bconfigurations\b', 'settings', re.sub(r'\bconfiguration\b', 'setting', t))
    if name == 'semicolon':
        return t.replace('. ', '; ')
    if name == 'discourse_prefix':
        return 'Overall, ' + t
    if name == 'no_terminal_period':
        return t.rstrip().rstrip('.')
    raise KeyError(name)


def _metrics_bench(truth, pred):
    tp = sum(t and p for t, p in zip(truth, pred))
    fp = sum((not t) and p for t, p in zip(truth, pred))
    fn = sum(t and (not p) for t, p in zip(truth, pred))
    tn = sum((not t) and (not p) for t, p in zip(truth, pred))
    n = len(truth)
    return {
        'tp': tp, 'fp': fp, 'fn': fn, 'tn': tn,
        'tpr': round(tp / (tp + fn), 4) if tp + fn else None,
        'fpr': round(fp / (fp + tn), 4) if fp + tn else None,
        'accuracy': round((tp + tn) / n, 4),
        'kappa': round(cohen_kappa([int(x) for x in truth], [int(x) for x in pred]), 4),
    }


def surface_perturbations(results=RES):
    sources = gsa.load_benchmark_sources(Path(results))
    items, _ = gsa.build_benchmark(sources)
    router = gpa.Router([pg.normalize(it['explanation']) for it in items])
    truth = [it['kind'] == 'violation' for it in items]
    out = []
    base_pred = {}
    for name, desc in PERTURBATIONS:
        lit, struct, two = [], [], []
        lit_ab = str_ab = tt_ab = 0
        for it in items:
            t = perturb(name, it['explanation'])
            ev, allowed = sources[it['source']]
            facts = vg.Facts(ev, allowed)
            ans = {'config': it['config'], 'cited_ids': it['cited_ids'], 'explanation': t}
            g = vg.gate_answer(ans, ev, allowed)
            lit.append(bool(g['flags']))
            lit_ab += int(bool(g['incomplete']))
            sents = pg.structural_check(t, facts, it['cited_ids'], it['config'])
            vs = [pg.sentence_verdict(s) for s in sents]
            sv = ('violation' if 'violation' in vs else 'valid' if 'valid' in vs
                  else 'abstain' if 'abstain' in vs else 'none')
            struct.append(sv == 'violation')
            str_ab += int(sv in ('abstain', 'none'))
            r = gpa.two_tier_item(t, facts, it['cited_ids'], it['config'], router, 0.5)
            two.append(bool(r['flagged']))
            tt_ab += int(bool(r['abstain']))
        rec = {'name': name, 'description': desc,
               'literal': {**_metrics_bench(truth, lit), 'abstain': lit_ab},
               'structural': {**_metrics_bench(truth, struct), 'abstain': str_ab},
               'two_tier_0_5': {**_metrics_bench(truth, two), 'abstain': tt_ab}}
        if name == 'identity':
            base_pred = {'literal': lit, 'structural': struct, 'two_tier_0_5': two}
            rec['verdict_changes_vs_identity'] = {'literal': 0, 'structural': 0, 'two_tier_0_5': 0}
        else:
            rec['verdict_changes_vs_identity'] = {
                'literal': sum(a != b for a, b in zip(base_pred['literal'], lit)),
                'structural': sum(a != b for a, b in zip(base_pred['structural'], struct)),
                'two_tier_0_5': sum(a != b for a, b in zip(base_pred['two_tier_0_5'], two)),
            }
        out.append(rec)
    return out


def nested_validation(results=RES):
    gp = json.loads((Path(results) / 'gate-paraphrase/summary.json').read_text())
    out = {}
    for key, n in (('nested_source', 6), ('nested_template', 27)):
        sec = gp.get(key)
        if not sec:
            continue
        thetas = sorted({v['theta'] for v in sec['chosen'].values()})
        out[key] = {
            'folds': sec['groups'],
            'theta_chosen_per_fold_unique': thetas,
            'all_folds_theta_zero': thetas == [0.0],
            'out_of_fold_confusion': sec['out_of_fold']['confusion'],
            'out_of_fold_tpr': sec['out_of_fold']['tpr'],
            'out_of_fold_fpr': sec['out_of_fold']['fpr'],
            'out_of_fold_kappa': sec['out_of_fold']['kappa'],
            'out_of_fold_abstain': sec['out_of_fold_abstain'],
        }
    return out


def reread_anatomy(results=RES, paper=PAPER):
    results, paper = Path(results), Path(paper)
    key = json.loads((paper / 'annotation-blind-extension/extension_key.json').read_text())['sheet1']
    rows2 = list(csv.DictReader((paper / 'annotation-blind-extension/sheet1_oos_and_iaa_completed.csv')
                                .open(encoding='utf-8-sig')))
    by2 = {r['blind_id']: r for r in rows2}
    rows1 = list(csv.DictReader((paper / 'annotation-round3/taskB-sqlite.csv').open(encoding='utf-8-sig')))
    first = {r['id']: r['contains_misstatement'].strip().lower() == 'yes' for r in rows1}
    expl_by_id = {r['id']: r.get('explanation', '') for r in rows1}
    items = {it['id']: it for it in gsa._taskb_items(results, paper)}
    tb = [x for x in key if x['source_dataset'] == 'sqlite_taskb']

    second = {}
    gate = {}
    for x in tb:
        sid = x['original_id']
        second[sid] = by2[x['blind_id']]['has_factual_error'].strip().upper() == 'Y'
        gate[sid] = bool(items[sid]['flagged'])

    # duplicate groups by explanation hash
    groups = collections.defaultdict(list)
    for x in tb:
        groups[x['explanation_sha256']].append(x)
    dup_groups = []
    for h, xs in groups.items():
        if len(xs) < 2:
            continue
        g = []
        for x in sorted(xs, key=lambda z: z['original_id']):
            sid = x['original_id']
            r = by2[x['blind_id']]
            g.append({
                'blind_id': x['blind_id'], 'id': sid, 'model': x['model'], 'seed': x['seed'],
                'second_label': 'Y' if second[sid] else 'N',
                'second_note': r.get('notes', ''),
                'second_error_type': r.get('error_type', ''),
                'first_label': 'yes' if first[sid] else 'no',
                'first_note': x.get('existing_human_note', ''),
                'gate_flagged': gate[sid], 'gate_rules': items[sid]['rules'],
                'explanation_head': expl_by_id[sid][:220],
            })
        dup_groups.append({'sha256': h, 'n': len(g), 'items': g})
    # majority of the rater's own three labels within each duplicate group, as a
    # sensitivity check for the intra-rater inconsistency
    aligned = dict(second)
    conflicts = 0
    aligned_conflicts = 0
    for grp in dup_groups:
        labs = [it['second_label'] == 'Y' for it in grp['items']]
        maj = sum(labs) * 2 > len(labs)
        for it in grp['items']:
            lab = it['second_label'] == 'Y'
            if lab != maj:
                conflicts += 1
                aligned[it['id']] = maj
                aligned_conflicts += 1
    ids = sorted(second)
    y_second = [second[i] for i in ids]
    y_first = [first[i] for i in ids]
    y_aligned = [aligned[i] for i in ids]
    g_arr = [gate[i] for i in ids]
    agree_second = sum(a == b for a, b in zip(y_first, y_second))
    agree_aligned = sum(a == b for a, b in zip(y_first, y_aligned))
    kappa_second = cohen_kappa([int(x) for x in y_first], [int(x) for x in y_second])
    kappa_aligned = cohen_kappa([int(x) for x in y_first], [int(x) for x in y_aligned])

    def confusion(truth, pred):
        """Truth = human reading, pred = gate flag."""
        tp = sum(bool(x) and bool(y) for x, y in zip(truth, pred))
        fp = sum((not x) and bool(y) for x, y in zip(truth, pred))
        fn = sum(bool(x) and (not y) for x, y in zip(truth, pred))
        tn = sum((not x) and (not y) for x, y in zip(truth, pred))
        return {'tp': tp, 'fp': fp, 'fn': fn, 'tn': tn, 'agreements': tp + tn, 'n': len(truth)}

    gate_vs_second = confusion(y_second, g_arr)
    gate_vs_second_aligned = confusion(y_aligned, g_arr)
    gate_vs_first_c = confusion(y_first, g_arr)
    disagree_items = [i for i in ids if first[i] != second[i]]
    gate_second_dis = [i for i in ids if gate[i] != second[i]]
    on_human_disagree = [i for i in gate_second_dis if first[i] != second[i]]
    other = [i for i in gate_second_dis if first[i] == second[i]]

    return {
        'duplicate_groups': dup_groups,
        'duplicate_consistency': {
            'groups': len(dup_groups),
            'items': sum(g['n'] for g in dup_groups),
            'recorded_conflicts_within_group': conflicts,
            'majority_aligned_conflicts': aligned_conflicts,
            'second_reading_yes': sum(y_second),
            'aligned_second_yes': sum(y_aligned),
            'first_reading_yes': sum(y_first),
            'agreement_first_vs_second': f'{agree_second}/{len(ids)}',
            'agreement_first_vs_second_rate': round(agree_second / len(ids), 4),
            'kappa_first_vs_second': round(kappa_second, 4),
            'agreement_first_vs_aligned': f'{agree_aligned}/{len(ids)}',
            'agreement_first_vs_aligned_rate': round(agree_aligned / len(ids), 4),
            'kappa_first_vs_aligned': round(kappa_aligned, 4),
            'aligned_relabels': {k: ('Y' if aligned[k] else 'N') for k in ids if aligned[k] != second[k]},
        },
        'gate_vs_second_reading': {**gate_vs_second, 'disagreements': gate_vs_second['n'] - gate_vs_second['agreements']},
        'gate_vs_second_reading_aligned': {**gate_vs_second_aligned,
                                           'disagreements': gate_vs_second_aligned['n'] - gate_vs_second_aligned['agreements']},
        'gate_vs_first_reading': {**gate_vs_first_c, 'disagreements': gate_vs_first_c['n'] - gate_vs_first_c['agreements']},
        'human_disagreement_items': disagree_items,
        'gate_vs_second_disagreement_on_human_disagreement': len(on_human_disagree),
        'gate_vs_second_disagreement_elsewhere': other,
        'gate_false_positive_vs_first': [i for i in ids if gate[i] and not first[i]],
    }


def evaluate(res=RES, paper=PAPER):
    sp = surface_perturbations(res)
    identity = next(x for x in sp if x['name'] == 'identity')
    if identity['literal']['tp'] != 192 or identity['literal']['fp'] != 11 \
            or identity['structural']['tp'] != 216 or identity['structural']['fp'] != 0:
        raise RuntimeError('identity perturbation does not match the committed 432 benchmark result')
    return {
        'scope': 'committed benchmark builders, frozen gate modules and released blind sheets only; '
                 'no model call, no new label, no human reading',
        'surface_perturbations': sp,
        'nested_validation': nested_validation(res),
        'reread_anatomy': reread_anatomy(res, paper),
    }


def _pct(num, den):
    """Percentage at one decimal from the exact counts (not from a 4-decimal rate).

    Rounding the stored rate first turns 4/216 = 1.8519% into 0.0185 and then
    100 * 0.0185 into 1.85, which Python formats as 1.8; the exact ratio gives
    1.9, matching the 1.9% shown for theta = 0.5 in Tables 7 and 70.
    """
    return f"{100 * num / den:.1f}" if den else "0.0"


def _row(name, m):
    return (f"{name} & {m['tp']}/{m['fp']}/{m['fn']}/{m['tn']} & {_pct(m['tp'], m['tp'] + m['fn'])} & "
            f"{_pct(m['fp'], m['fp'] + m['tn'])} & {m['kappa']:.2f} & {m['abstain']}")


def write_tex(out, path):
    L = []
    L.append('\\begin{adjustbox}{max width=\\textwidth}')
    L.append('{\\scriptsize\\setlength{\\tabcolsep}{2pt}')
    L.append('\\begin{tabular}{@{}lrrrrrr@{}}')
    L.append('\\toprule')
    L.append('Perturbation & Literal TP/FP/FN/TN & TPR & FPR & $\\kappa$ & Abst. & Changed \\\\')
    L.append('\\midrule')
    for p in out['surface_perturbations']:
        m = p['literal']
        L.append(f"{p['name'].replace('_', ' ')} & {m['tp']}/{m['fp']}/{m['fn']}/{m['tn']} & "
                 f"{_pct(m['tp'], m['tp'] + m['fn'])} & {_pct(m['fp'], m['fp'] + m['tn'])} & "
                 f"{m['kappa']:.2f} & {m['abstain']} & "
                 f"{p['verdict_changes_vs_identity']['literal']} \\\\")
    L.append('\\bottomrule')
    L.append('\\end{tabular}')
    L.append('}')
    L.append('\\end{adjustbox}')
    L.append('\\par\\vspace{3pt}')
    L.append('\\begin{adjustbox}{max width=\\textwidth}')
    L.append('{\\scriptsize\\setlength{\\tabcolsep}{2pt}')
    L.append('\\begin{tabular}{@{}lrrrrrr@{}}')
    L.append('\\toprule')
    L.append('Perturbation & Structural TP/FP/FN/TN & TPR & FPR & $\\kappa$ & Abst. & Two-tier TPR/FPR \\\\')
    L.append('\\midrule')
    for p in out['surface_perturbations']:
        m = p['structural']
        t = p['two_tier_0_5']
        L.append(f"{p['name'].replace('_', ' ')} & {m['tp']}/{m['fp']}/{m['fn']}/{m['tn']} & "
                 f"{_pct(m['tp'], m['tp'] + m['fn'])} & {_pct(m['fp'], m['fp'] + m['tn'])} & "
                 f"{m['kappa']:.2f} & {m['abstain']} & "
                 f"{_pct(t['tp'], t['tp'] + t['fn'])}/{_pct(t['fp'], t['fp'] + t['tn'])} \\\\")
    L.append('\\bottomrule')
    L.append('\\end{tabular}')
    L.append('}')
    L.append('\\end{adjustbox}')
    Path(path).write_text('\n'.join(L) + '\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=str(RES / 'structural-robustness'))
    ap.add_argument('--tex', default=str(PAPER / 'structural-robustness.tex'))
    args = ap.parse_args()
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    res = evaluate()
    (out_dir / 'summary.json').write_text(json.dumps(res, indent=1) + '\n')
    write_tex(res, args.tex)
    for p in res['surface_perturbations']:
        l, s, t = p['literal'], p['structural'], p['two_tier_0_5']
        print(f"{p['name']:20s} lit {l['tp']}/{l['fp']} ab{l['abstain']} ch{p['verdict_changes_vs_identity']['literal']:3d} | "
              f"struct {s['tp']}/{s['fp']} ab{s['abstain']} ch{p['verdict_changes_vs_identity']['structural']:3d} | "
              f"2tier {t['tp']}/{t['fp']} ab{t['abstain']} ch{p['verdict_changes_vs_identity']['two_tier_0_5']:3d}")
    print('nested:', json.dumps(res['nested_validation'])[:400])
    d = res['reread_anatomy']['duplicate_consistency']
    print('dupes:', d)
    r = res['reread_anatomy']
    print('gate vs second:', r['gate_vs_second_reading'], 'aligned:', r['gate_vs_second_reading_aligned'])
    print('gate vs first:', r['gate_vs_first_reading'])
    print('disagree items:', r['human_disagreement_items'], 'on human dis:', r['gate_vs_second_disagreement_on_human_disagreement'],
          'elsewhere:', r['gate_vs_second_disagreement_elsewhere'])


if __name__ == '__main__':
    main()
