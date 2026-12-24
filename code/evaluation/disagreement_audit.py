#!/usr/bin/env python3
"""Decompose the annotation disagreements of the claim audit (saved labels only).

Every number here is recomputed from the released label sheets; no new label,
annotator or model call is involved. The script has two parts:

1. The 97-claim blind panel: the author-verified labels and the three blind
   non-author annotators (``paper/second-annotator-labels.csv``,
   ``third-annotator-labels.csv``, ``fourth-annotator-labels.csv``). It reports
   agreement indices beyond Cohen's kappa (PABAK, Gwet's AC1, positive and
   negative agreement), classifies every pairwise disagreement by its stated
   cause, and recomputes kappa after excluding (i) the two rows whose blind
   sheet showed a sentence from another seed (ids 48 and 53) and (ii) the five
   claims whose sentence restricts ``all retrieval runs`` with the parenthetical
   ``(runs 0--5)`` (ids 58, 63, 69, 73 and 77). It also reports the
   majority-of-three non-author reading (36/97 misstated) and its exact paired
   contrast with the verified 41/97.

2. The SQLite Task B explanations (n=27) labeled by the independent non-author
   annotator and re-read by an author (``paper/annotation-round3/taskB-sqlite.csv``
   and ``paper/annotation-blind-extension/sheet1_oos_and_iaa_completed.csv``):
   the 2x2 confusion table, raw agreement, kappa, PABAK, Gwet AC1, positive and
   negative agreement, the exact McNemar test of the marginal shift (7 vs 2),
   the split by complete vs incomplete rationales, and the duplicate-text pairs
   on which the two readings differ.

    python3 disagreement_audit.py evaluate --results results --paper ../../paper \
        --out results/disagreement-audit --tex-panel panel.tex --tex-taskb taskb.tex
"""
import argparse
import collections
import csv
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = HERE / 'results'
PAPER = HERE.parent.parent / 'paper'

MISSTATED = {'wrong', 'wrong attribution', 'wrong unit', 'overstated'}
LABELS7 = ['correct', 'overstated', 'wrong', 'partly wrong', 'wrong unit',
           'wrong attribution', 'unsupported prior']
ANNOTATORS = [
    ('annotator1', 'second-annotator-labels.csv', 'second_annotator'),
    ('annotator2', 'third-annotator-labels.csv', 'third_annotator'),
    ('annotator3', 'fourth-annotator-labels.csv', 'fourth_annotator'),
]

# Items whose sentence writes "lowest across all retrieval runs (runs 0--5)":
# the author-verified label reads "all retrieval runs" as all ten blocks
# (overstated); two blind annotators read the parenthetical as a restriction
# (correct).
SCOPE_ITEMS = [58, 63, 69, 73, 77]
# Rows 48 and 53: the sheet handed to annotator 2 showed a sentence from another
# seed (documented in claim-audit.json under third_annotator.disagreements).
STALE_SHEET_ROWS = [48, 53]
DISAGREEMENT_CAUSES = [
    ('scope_parenthetical', 'Parenthetical scope: ``all retrieval runs (runs 0--5)\'\'',
     [(a, i) for a in ('annotator2', 'annotator3') for i in SCOPE_ITEMS]),
    ('part_whole_boundary', 'Part--whole boundary (``partly wrong\'\')',
     [('annotator1', 11), ('annotator2', 25), ('annotator3', 11), ('annotator3', 43)]),
    ('significance_strictness', '``Significantly lower\'\' with no test',
     [('annotator1', i) for i in (19, 21, 27)]),
    ('range_basis', 'Range of cited runs vs all runs',
     [('annotator1', 33), ('annotator2', 55)]),
    ('stale_sheet_row', 'Stale blind-sheet row (another seed\'s sentence)',
     [('annotator2', i) for i in STALE_SHEET_ROWS]),
]


# ---------------------------------------------------------------------------
# Statistics
# ---------------------------------------------------------------------------
def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return (0.0, 0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(p, 4), round(max(0.0, c - h), 4), round(min(1.0, c + h), 4))


def cohen_kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = collections.Counter(a), collections.Counter(b)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / n ** 2
    return (po, (po - pe) / (1 - pe) if pe < 1 else 1.0)


def pabak(a, b):
    """Prevalence-adjusted bias-adjusted kappa for two binary raters."""
    return 2 * sum(x == y for x, y in zip(a, b)) / len(a) - 1


def gwet_ac1_binary(a, b):
    """Gwet's AC1 for two binary raters (0/1); chance agreement from the pooled rate."""
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pi = (sum(a) + sum(b)) / (2 * n)
    pe = 2 * pi * (1 - pi)
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


def positive_negative_agreement(a, b):
    """Byrt et al. positive and negative agreement for binary 0/1 ratings."""
    n = len(a)
    both1 = sum(1 for x, y in zip(a, b) if x == 1 and y == 1)
    both0 = sum(1 for x, y in zip(a, b) if x == 0 and y == 0)
    pos_n = sum(a) + sum(b)
    neg_n = 2 * n - pos_n
    return (2 * both1 / pos_n if pos_n else None,
            2 * both0 / neg_n if neg_n else None)


def mcnemar_exact(b, c):
    """Exact two-sided McNemar p from the two discordant counts (binomial, p=0.5)."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(0, k + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def binary_label(label):
    return 1 if label.strip().lower() in MISSTATED else 0


# ---------------------------------------------------------------------------
# 97-claim blind panel
# ---------------------------------------------------------------------------
def load_panel(results, paper):
    audit = json.loads((Path(results) / 'model-audit-summary/claim-audit.json').read_text())
    claims = audit['claims']
    if len(claims) != 97:
        raise SystemExit(f'expected 97 audited claims, found {len(claims)}')
    verified = [c['verdict'] for c in claims]
    labels = {}
    for name, fname, _ in ANNOTATORS:
        rows = list(csv.DictReader((Path(paper) / fname).open(encoding='utf-8-sig')))
        if len(rows) != 97:
            raise SystemExit(f'{fname}: expected 97 rows, found {len(rows)}')
        labels[name] = [r['second_label'].strip().lower() for r in rows]
    return claims, verified, labels


def disagreement_pairs(verified, labels):
    out = []
    for name, _, _ in ANNOTATORS:
        for i, (v, a) in enumerate(zip(verified, labels[name])):
            if v != a:
                out.append((name, i))
    return out


def annotator_stats(verified, labels, ids=None):
    if ids is None:
        ids = list(range(len(verified)))
    v7 = [verified[i] for i in ids]
    a7 = [labels[i] for i in ids]
    vb = [binary_label(x) for x in v7]
    ab = [binary_label(x) for x in a7]
    po7, k7 = cohen_kappa(v7, a7)
    po2, k2 = cohen_kappa(vb, ab)
    ppos, pneg = positive_negative_agreement(vb, ab)
    return {
        'n': len(ids),
        'agree_7_count': sum(x == y for x, y in zip(v7, a7)),
        'agreement_7': round(po7, 4),
        'kappa_7': round(k7, 4),
        'agree_binary_count': sum(x == y for x, y in zip(vb, ab)),
        'agreement_binary': round(po2, 4),
        'agreement_binary_wilson': wilson(sum(x == y for x, y in zip(vb, ab)), len(ids)),
        'kappa_binary': round(k2, 4),
        'pabak': round(pabak(vb, ab), 4),
        'gwet_ac1': round(gwet_ac1_binary(vb, ab), 4),
        'positive_agreement': None if ppos is None else round(ppos, 4),
        'negative_agreement': None if pneg is None else round(pneg, 4),
        'annotator_misstated_count': sum(ab),
    }


def evaluate_panel(results, paper):
    claims, verified, labels = load_panel(results, paper)
    vb = [binary_label(x) for x in verified]
    all_ids = list(range(97))
    no_stale = [i for i in all_ids if i not in STALE_SHEET_ROWS]
    no_boundary = [i for i in all_ids if i not in STALE_SHEET_ROWS and i not in SCOPE_ITEMS]

    out = {
        'n': 97,
        'verified_misstated_count': sum(vb),
        'verified_misstated_wilson': wilson(sum(vb), 97),
        'annotators': {},
        'disagreement_count': {},
        'sensitivity': {
            'exclude_stale_sheet_rows': {'n': len(no_stale), 'ids': STALE_SHEET_ROWS},
            'exclude_stale_and_scope_items': {'n': len(no_boundary),
                                              'ids': STALE_SHEET_ROWS + SCOPE_ITEMS},
        },
    }
    for name, _, _ in ANNOTATORS:
        a = labels[name]
        out['annotators'][name] = {
            'all': annotator_stats(verified, a, all_ids),
            'excl_stale_sheet_rows': annotator_stats(verified, a, no_stale),
            'excl_stale_and_scope': annotator_stats(verified, a, no_boundary),
        }
        out['disagreement_count'][name] = sum(1 for v, x in zip(verified, a) if v != x)

    # Classify every pairwise disagreement; assert the classification covers all.
    pairs = disagreement_pairs(verified, labels)
    classified = []
    for cause, label, members in DISAGREEMENT_CAUSES:
        for member in members:
            classified.append((cause, member[0], member[1]))
    if sorted((a, i) for _, a, i in classified) != sorted(pairs):
        raise SystemExit('disagreement classification does not match the sheets: '
                         f'pairs={sorted(pairs)} classified={sorted((a, i) for _, a, i in classified)}')
    # each pair's stated verified/annotator labels for the record
    by_cause = collections.defaultdict(list)
    for cause, a, i in classified:
        by_cause[cause].append({'annotator': a, 'id': i, 'verified': verified[i],
                                'annotator_label': labels[a][i], 'claim': claims[i]['claim']})
    out['disagreement_total'] = len(pairs)
    out['disagreement_classification'] = {
        cause: {'label': label, 'pairs': len(by_cause.get(cause, [])),
                'share': round(len(by_cause.get(cause, [])) / len(pairs), 4) if pairs else 0.0,
                'items': sorted({x['id'] for x in by_cause.get(cause, [])}),
                'detail': by_cause.get(cause, [])}
        for cause, label, _ in DISAGREEMENT_CAUSES
    }

    # Majority of the three blind non-author annotators (binary misstated if >=2).
    maj = []
    for i in range(97):
        s = sum(binary_label(labels[n][i]) for n, _, _ in ANNOTATORS)
        maj.append(1 if s >= 2 else 0)
    diff_author = [i for i in range(97) if vb[i] != maj[i]]
    out['majority_of_three'] = {
        'misstated_count': sum(maj),
        'misstated_rate': round(sum(maj) / 97, 4),
        'misstated_wilson': wilson(sum(maj), 97),
        'agreement_with_verified_count': 97 - len(diff_author),
        'agreement_with_verified': round((97 - len(diff_author)) / 97, 4),
        'differences': [{'id': i, 'verified': verified[i], 'majority_blind': maj[i],
                         'blind_labels': [labels[n][i] for n, _, _ in ANNOTATORS]} for i in diff_author],
        'differences_are_scope_items': all(i in SCOPE_ITEMS for i in diff_author),
    }
    b, c = sum(1 for i in diff_author if vb[i] == 1), sum(1 for i in diff_author if maj[i] == 1)
    out['majority_of_three']['mcnemar_vs_verified'] = {
        'verified_yes_majority_no': b, 'verified_no_majority_yes': c,
        'exact_p': round(mcnemar_exact(b, c), 6),
    }
    out['sensitivity']['rate_verified'] = {'count': sum(vb), 'n': 97,
                                           'pct': round(100 * sum(vb) / 97, 1),
                                           'wilson': wilson(sum(vb), 97)}
    out['sensitivity']['rate_non_author_majority'] = {
        'count': sum(maj), 'n': 97, 'pct': round(100 * sum(maj) / 97, 1),
        'wilson': wilson(sum(maj), 97)}

    # Intra-panel consistency: how many items are unanimous among the 4 raters.
    unanimous = sum(1 for i in range(97)
                    if len({verified[i]} | {labels[n][i] for n, _, _ in ANNOTATORS}) == 1)
    out['unanimous_four_raters'] = unanimous
    out['items_with_any_disagreement'] = len({i for _, i in pairs})
    return out


# ---------------------------------------------------------------------------
# SQLite Task B two readings (n=27)
# ---------------------------------------------------------------------------
def load_taskb(results, paper):
    paper = Path(paper)
    results = Path(results)
    rows = list(csv.DictReader((paper / 'annotation-round3/taskB-sqlite.csv').open(encoding='utf-8')))
    key = {x['id']: x for x in json.loads((paper / 'annotation-round3/taskB-key.json').read_text())}
    recs = [json.loads(x) for x in (results / 'domain-sqlite/records.jsonl').read_text().splitlines()
            if x.strip()]
    idx = {(r['model'], str(r['seed']), r.get('variant')): r for r in recs
           if r.get('status') == 'valid' and isinstance(r.get('answer'), dict)}
    key1 = json.loads((paper / 'annotation-blind-extension/extension_key.json').read_text())['sheet1']
    kb = {x['blind_id']: x for x in key1}
    sheet1 = list(csv.DictReader(
        (paper / 'annotation-blind-extension/sheet1_oos_and_iaa_completed.csv').open(encoding='utf-8-sig')))
    second = {r['blind_id']: r for r in sheet1
              if kb[r['blind_id']]['source_dataset'] != 'unseen_106'}
    orig_to_blind = {kb[b]['original_id']: b for b in second}
    # gate incompleteness (truncated rationale) comes from the frozen gate reader
    try:
        import verifier_gate as vg
        import verifier_gate_heldout as vgh
    except Exception:  # pragma: no cover - only if run outside the repository
        vg = vgh = None
    out = []
    for row in rows:
        sid = row['id']
        k = key[sid]
        first = row['contains_misstatement'].strip().lower() == 'yes'
        bid = orig_to_blind[sid]
        second_yes = second[bid]['has_factual_error'].strip() == 'Y'
        incomplete = None
        if vg is not None:
            r = idx[(k['model'], str(k['seed']), 'full')]
            ans, ev, allowed = vgh._ctx_answer(r)
            incomplete = bool(vg.gate_answer(ans, ev, allowed)['incomplete'])
        out.append({'id': sid, 'blind_id': bid, 'model': k['model'], 'seed': str(k['seed']),
                    'explanation': row['explanation'], 'first': first, 'second': second_yes,
                    'incomplete': incomplete})
    return out


def evaluate_taskb(results, paper):
    items = load_taskb(results, paper)
    first = [1 if x['first'] else 0 for x in items]
    second = [1 if x['second'] else 0 for x in items]
    po, kappa = cohen_kappa(first, second)
    ppos, pneg = positive_negative_agreement(first, second)
    c = {
        'both_yes': sum(1 for a, b in zip(first, second) if a and b),
        'first_no_second_yes': sum(1 for a, b in zip(first, second) if (not a) and b),
        'first_yes_second_no': sum(1 for a, b in zip(first, second) if a and not b),
        'both_no': sum(1 for a, b in zip(first, second) if (not a) and (not b)),
    }
    agree = c['both_yes'] + c['both_no']
    out = {
        'n': len(items),
        'first_yes': sum(first), 'second_yes': sum(second),
        'confusion': c,
        'agree_count': agree,
        'agreement': round(po, 4),
        'agreement_wilson': wilson(agree, len(items)),
        'kappa': round(kappa, 4),
        'pabak': round(pabak(first, second), 4),
        'gwet_ac1': round(gwet_ac1_binary(first, second), 4),
        'positive_agreement': None if ppos is None else round(ppos, 4),
        'negative_agreement': None if pneg is None else round(pneg, 4),
        'mcnemar_marginal': {
            'first_no_second_yes': c['first_no_second_yes'],
            'first_yes_second_no': c['first_yes_second_no'],
            'exact_p': round(mcnemar_exact(c['first_no_second_yes'], c['first_yes_second_no']), 6),
        },
    }
    # split by completeness of the rationale (from the frozen gate reader)
    if all(x['incomplete'] is not None for x in items):
        out['by_completeness'] = {}
        for key, flag in (('complete', False), ('incomplete', True)):
            sub = [x for x in items if x['incomplete'] is flag]
            f = [1 if x['first'] else 0 for x in sub]
            s = [1 if x['second'] else 0 for x in sub]
            cc = {'both_yes': sum(1 for a, b in zip(f, s) if a and b),
                  'first_no_second_yes': sum(1 for a, b in zip(f, s) if (not a) and b),
                  'first_yes_second_no': sum(1 for a, b in zip(f, s) if a and not b),
                  'both_no': sum(1 for a, b in zip(f, s) if (not a) and (not b))}
            out['by_completeness'][key] = {
                'n': len(sub), 'confusion': cc,
                'agree_count': cc['both_yes'] + cc['both_no'],
                'agreement': round((cc['both_yes'] + cc['both_no']) / len(sub), 4) if sub else None,
                'kappa': round(cohen_kappa(f, s)[1], 4) if sub else None,
            }
    # duplicate explanation texts: how often does each reading give one label to one text?
    groups = collections.defaultdict(list)
    for x in items:
        groups[x['explanation']].append(x)
    dups = []
    for text, g in groups.items():
        if len(g) > 1:
            dups.append({'ids': [x['id'] for x in g], 'blind_ids': [x['blind_id'] for x in g],
                         'n': len(g), 'first_labels': ['Y' if x['first'] else 'N' for x in g],
                         'second_labels': ['Y' if x['second'] else 'N' for x in g],
                         'first_consistent': len({x['first'] for x in g}) == 1,
                         'second_consistent': len({x['second'] for x in g}) == 1,
                         'excerpt': text[:80]})
    distinct = {}
    if dups:
        D = [g for g in groups.values() if len(g) > 1]
        # distinct-text view: first label (consistent) vs majority of the second labels
        f2, s2 = [], []
        for g in groups.values():
            f2.append(1 if sum(x['first'] for x in g) * 2 > len(g) else 0)
            s2.append(1 if sum(x['second'] for x in g) * 2 >= len(g) else 0)
        dpo, dk = cohen_kappa(f2, s2)
        distinct = {'n': len(groups), 'agree_count': sum(x == y for x, y in zip(f2, s2)),
                    'agreement': round(dpo, 4), 'kappa': round(dk, 4)}
    out['duplicate_groups'] = dups
    out['distinct_texts'] = distinct
    # error types of the seven first-no/second-yes disagreements, from the
    # committed blind-extension summary (the notes written by the second rater)
    try:
        ext = json.loads((Path(results) / 'blind-extension/summary.json').read_text())
        dis = ext['taskb']['iaa_first_vs_second'].get('disagreements', [])
        types = collections.Counter()
        dirs = collections.Counter()
        for d in dis:
            dirs[d['direction']] += 1
            if d['direction'] == 'first_no_second_yes':
                types[d.get('second_error_type') or 'none'] += 1
        out['disagreement_directions'] = dict(dirs)
        out['disagreement_error_types_first_no_second_yes'] = dict(types)
    except Exception:
        pass
    return out


def evaluate(results=RES, paper=PAPER):
    return {'panel_97': evaluate_panel(results, paper),
            'taskb_27': evaluate_taskb(results, paper),
            'source': 'recomputed from released label sheets; no new label or call; '
                      'no gold adjudication of the boundary items is claimed'}


# ---------------------------------------------------------------------------
# LaTeX tables
# ---------------------------------------------------------------------------
def _f(x, d=3):
    return f'{x:.{d}f}'


def tex_panel(res):
    p = res['panel_97']
    names = {'annotator1': 'Annotator 1', 'annotator2': 'Annotator 2', 'annotator3': 'Annotator 3'}
    lines = [r'\begin{tabular}{@{}lrrrrrrr@{}}', r'\toprule',
             r'& \multicolumn{5}{c}{All 97 claims} & \multicolumn{2}{c}{$\kappa_2$ excluding} \\',
             r'\cmidrule(lr){2-6}\cmidrule(lr){7-8}',
             r'Annotator (vs.\ verified) & Agr. & $\kappa_7$ & $\kappa_2$ & PABAK & AC1 & stale (95) & +scope (90) \\',
             r'\midrule']
    for name, _, _ in ANNOTATORS:
        a = p['annotators'][name]
        all97, no_stale, no_bound = a['all'], a['excl_stale_sheet_rows'], a['excl_stale_and_scope']
        lines.append(f"{names[name]} ({p['disagreement_count'][name]} dis.) & "
                     f"{100 * all97['agreement_binary']:.1f} & {_f(all97['kappa_7'], 3)} & "
                     f"{_f(all97['kappa_binary'], 3)} & {_f(all97['pabak'], 3)} & "
                     f"{_f(all97['gwet_ac1'], 3)} & {_f(no_stale['kappa_binary'], 3)} & "
                     f"{_f(no_bound['kappa_binary'], 3)} \\\\")
    lines += [r'\midrule',
              r'\multicolumn{8}{@{}l}{\textit{Decomposition of the 21 pairwise disagreements (3 annotators $\times$ 97 items)}} \\']
    order = ['scope_parenthetical', 'part_whole_boundary', 'significance_strictness',
             'range_basis', 'stale_sheet_row']
    for key in order:
        c = p['disagreement_classification'][key]
        items = ','.join(str(i) for i in c['items'])
        lines.append(f"{c['label']} & \\multicolumn{{3}}{{r}}{c['pairs']} & "
                     f"\\multicolumn{{4}}{{r}}{{{100 * c['share']:.1f}\\%}} \\\\")
    lines += [r'\midrule',
              f"Non-author majority vs.\\ verified & \\multicolumn{{7}}{{r}}{{"
              f"{p['majority_of_three']['misstated_count']}/97 = "
              f"{100 * p['majority_of_three']['misstated_rate']:.1f}\\% vs.\\ "
              f"{p['verified_misstated_count']}/97 = "
              f"{100 * p['verified_misstated_count'] / 97:.1f}\\%; "
              f"exact McNemar $p={p['majority_of_three']['mcnemar_vs_verified']['exact_p']:.4f}$}} \\\\",
              r'\bottomrule', r'\end{tabular}']
    return '\n'.join(lines) + '\n'


def tex_taskb(res):
    t = res['taskb_27']
    c = t['confusion']
    lo, hi = t['agreement_wilson'][1], t['agreement_wilson'][2]
    comp = t.get('by_completeness', {})
    dup = t['duplicate_groups']
    dup_mixed = sum(1 for g in dup if not g['second_consistent'])
    lines = [r'\begin{tabular}{@{}lr@{}}', r'\toprule',
             r'\multicolumn{2}{@{}l}{\textbf{SQLite Task B: two blind readings ($n=27$)}} \\', r'\midrule',
             f"Misstated (yes) & first {t['first_yes']}, second {t['second_yes']} \\\\",
             f"Confusion (YY / NY / YN / NN) & {c['both_yes']} / {c['first_no_second_yes']} / "
             f"{c['first_yes_second_no']} / {c['both_no']} \\\\",
             f"Agreement & {t['agree_count']}/27 = {100 * t['agreement']:.1f}\\% "
             f"(Wilson {100 * lo:.1f}--{100 * hi:.1f}\\%) \\\\",
             f"Cohen's $\\kappa$ & {_f(t['kappa'], 2)} \\\\",
             f"PABAK / Gwet AC1 & {_f(t['pabak'], 2)} / {_f(t['gwet_ac1'], 2)} \\\\",
             f"Positive / negative agreement & {100 * t['positive_agreement']:.1f}\\% / "
             f"{100 * t['negative_agreement']:.1f}\\% \\\\",
             f"Exact McNemar, marginal shift ({c['first_no_second_yes']} vs {c['first_yes_second_no']}) & "
             f"$p={t['mcnemar_marginal']['exact_p']:.3f}$ \\\\"]
    if comp:
        lines.append(f"Agreement, complete ($n={comp['complete']['n']}$) / incomplete ($n={comp['incomplete']['n']}$) & "
                     f"{100 * comp['complete']['agreement']:.1f}\\% / "
                     f"{100 * comp['incomplete']['agreement']:.1f}\\% \\\\")
    if t.get('distinct_texts'):
        d = t['distinct_texts']
        lines.append(f"Distinct texts ($n={d['n']}$) & {d['agree_count']}/{d['n']} = "
                     f"{100 * d['agreement']:.1f}\\% ($\\kappa={_f(d['kappa'], 2)}$) \\\\")
    lines.append(f"Duplicate texts labeled mixed (second / first) & {dup_mixed} of {len(dup)} / "
                 f"{sum(1 for g in dup if not g['first_consistent'])} of {len(dup)} \\\\")
    lines += [r'\bottomrule', r'\end{tabular}']
    return '\n'.join(lines) + '\n'


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest='cmd', required=True)
    e = sub.add_parser('evaluate', help='recompute the disagreement audit from released labels')
    e.add_argument('--results', type=Path, default=RES)
    e.add_argument('--paper', type=Path, default=PAPER)
    e.add_argument('--out', type=Path, default=HERE / 'results/disagreement-audit')
    e.add_argument('--tex-panel', type=Path, default=None)
    e.add_argument('--tex-taskb', type=Path, default=None)
    a = ap.parse_args()
    res = evaluate(a.results, a.paper)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / 'summary.json').write_text(json.dumps(res, indent=2, ensure_ascii=False) + '\n')
    if a.tex_panel:
        Path(a.tex_panel).write_text(tex_panel(res))
    if a.tex_taskb:
        Path(a.tex_taskb).write_text(tex_taskb(res))
    p, t = res['panel_97'], res['taskb_27']
    print(f"panel: verified misstated {p['verified_misstated_count']}/97; majority-of-three "
          f"{p['majority_of_three']['misstated_count']}/97 "
          f"(exact McNemar p={p['majority_of_three']['mcnemar_vs_verified']['exact_p']})")
    for name, _, _ in ANNOTATORS:
        a = p['annotators'][name]
        print(f"  {name}: agr {a['all']['agreement_binary']:.3f} k7 {a['all']['kappa_7']:.3f} "
              f"k2 {a['all']['kappa_binary']:.3f} -> excl stale {a['excl_stale_sheet_rows']['kappa_binary']:.3f} "
              f"-> excl stale+scope {a['excl_stale_and_scope']['kappa_binary']:.3f}")
    print('  disagreement causes:', {k: v['pairs'] for k, v in p['disagreement_classification'].items()})
    print(f"taskb: agree {t['agree_count']}/27 kappa {t['kappa']:.3f} PABAK {t['pabak']:.3f} "
          f"AC1 {t['gwet_ac1']:.3f} McNemar p={t['mcnemar_marginal']['exact_p']:.3f}")
    print('  confusion:', t['confusion'], 'distinct:', t.get('distinct_texts'))
    print('  duplicates mixed:', [(g['ids'], g['first_labels'], g['second_labels']) for g in t['duplicate_groups']])


if __name__ == '__main__':
    main()
