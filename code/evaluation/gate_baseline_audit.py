#!/usr/bin/env python3
"""Trivial baselines for the deterministic claim gate (saved data only).

The paper's gate is compared against three deliberately simple checkers on the
same four evaluation sets, with no new model call or label:

* number-only: flag the statement if any number in it does not occur in the
  evidence values or text at the written precision (no arithmetic, unit or
  context check);
* keyword-only: flag the statement if it contains any of a fixed list of
  superlative / quantifier / significance words, regardless of context;
* lexical overlap: rank statements by the Jaccard similarity of their tokens
  and the evidence text (threshold-free AUROC).

The sets are:
* stress432   - the code-frozen, author-constructed 432-statement benchmark
                (labels by construction; ``gate_stress_audit.build_benchmark``);
* blind60     - the 60-item blind sample of the 330 variant explanations, labeled by an LLM (Claude) check (not human annotation);
* taskb27     - the 27 SQLite Task B explanations labeled by the independent
                non-author blind annotator;
* unseen38    - the 38 unseen held-out explanations read blind by an author.

Gate numbers come from the committed summaries (``gate-stress/summary.json``
and ``blind-extension/summary.json``), not from a new gate run.

    python3 gate_baseline_audit.py evaluate --results results --paper ../../paper \
        --out results/gate-baselines --tex ../../paper/gate-baselines.tex
"""
import argparse
import csv
import json
import math
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = HERE / 'results'
PAPER = HERE.parent.parent / 'paper'

KEYWORDS = re.compile(
    r'\b(consistently|always|all|every|frequently|often|significantly|substantially|'
    r'outperform\w*|lower than any|faster than any|lowest|highest|minimum|maximum|'
    r'ranges?\s+(from|between)|below|under)\b', re.I)
NUMBER = re.compile(r'(?<![\w.])(\d+(?:\.\d+)?)(?![\w.])')
EVNUM = re.compile(r'-?\d+(?:\.\d+)?')
TOKEN = re.compile(r'[a-z0-9_]+')


# ---------------------------------------------------------------------------
# Naive checkers
# ---------------------------------------------------------------------------
def evidence_numbers(evidence):
    """All numbers in the evidence: structured values plus numeric tokens in text."""
    out = set()

    def walk(x):
        if isinstance(x, dict):
            for v in x.values():
                walk(v)
        elif isinstance(x, (list, tuple)):
            for v in x:
                walk(v)
        elif isinstance(x, bool):
            return
        elif isinstance(x, (int, float)):
            out.add(float(x))
        elif isinstance(x, str):
            for m in EVNUM.findall(x):
                try:
                    out.add(float(m))
                except ValueError:
                    pass
    walk(evidence)
    return out


def statement_numbers(text):
    return [(m, float(m)) for m in NUMBER.findall(text)]


def _supported(token, value, ev_numbers):
    decimals = len(token.split('.')[1]) if '.' in token else 0
    for e in ev_numbers:
        if abs(e - value) <= 1e-9:
            return True
        if decimals and abs(round(e, decimals) - value) < 10 ** (-decimals) / 2 + 1e-12:
            return True
        if decimals == 0 and abs(round(e) - value) < 1e-9 and abs(e - round(e)) < 1e-9:
            return True
    return False


def number_only_flag(text, evidence):
    """Flag if any number in the statement is absent from the evidence."""
    nums = statement_numbers(text)
    if not nums:
        return False
    evn = evidence_numbers(evidence)
    return any(not _supported(tok, val, evn) for tok, val in nums)


def keyword_only_flag(text):
    return bool(KEYWORDS.search(text))


def tokens(text):
    return TOKEN.findall(text.lower())


def evidence_text(evidence):
    return ' '.join(json.dumps(e, ensure_ascii=False) for e in evidence)


def jaccard(a, b):
    A, B = set(tokens(a)), set(tokens(b))
    return len(A & B) / len(A | B) if A | B else 0.0


# ---------------------------------------------------------------------------
# Metrics
# ---------------------------------------------------------------------------
def confusion(truth, pred):
    return {'tp': sum(bool(t) and bool(p) for t, p in zip(truth, pred)),
            'fp': sum((not t) and bool(p) for t, p in zip(truth, pred)),
            'fn': sum(bool(t) and (not p) for t, p in zip(truth, pred)),
            'tn': sum((not t) and (not p) for t, p in zip(truth, pred))}


def kappa(truth, pred):
    n = len(truth)
    po = sum(bool(a) == bool(b) for a, b in zip(truth, pred)) / n
    ct = sum(bool(x) for x in truth) / n
    cp = sum(bool(x) for x in pred) / n
    pe = ct * cp + (1 - ct) * (1 - cp)
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


def kappa_from_confusion(c):
    tp, fp, fn, tn = c['tp'], c['fp'], c['fn'], c['tn']
    n = tp + fp + fn + tn
    po = (tp + tn) / n
    pt = (tp + fn) / n
    pp = (tp + fp) / n
    pe = pt * pp + (1 - pt) * (1 - pp)
    return round((po - pe) / (1 - pe), 4) if pe < 1 else 1.0


def metrics(truth, pred):
    c = confusion(truth, pred)
    tp, fp, fn, tn = c['tp'], c['fp'], c['fn'], c['tn']
    n = len(truth)
    return {
        'n': n, **c,
        'tpr': round(tp / (tp + fn), 4) if tp + fn else None,
        'fpr': round(fp / (fp + tn), 4) if fp + tn else None,
        'ppv': round(tp / (tp + fp), 4) if tp + fp else None,
        'f1': round(2 * tp / (2 * tp + fp + fn), 4) if 2 * tp + fp + fn else 0.0,
        'accuracy': round((tp + tn) / n, 4),
        'kappa': round(kappa(truth, pred), 4),
    }


def auroc(scores, truth):
    pos = [s for s, t in zip(scores, truth) if t]
    neg = [s for s, t in zip(scores, truth) if not t]
    if not pos or not neg:
        return None
    wins = sum((p > q) + 0.5 * (p == q) for p in pos for q in neg)
    return round(wins / (len(pos) * len(neg)), 4)


# ---------------------------------------------------------------------------
# Data sets
# ---------------------------------------------------------------------------
def load_sets(results, paper):
    import gate_stress_audit as gs
    import verifier_gate as vg
    import verifier_gate_heldout as vgh
    import score_human_blind_extension as she

    results, paper = Path(results), Path(paper)
    sets = {}

    # 1. stress432 (labels by construction from the frozen evidence lists)
    sources = gs.load_benchmark_sources(results)
    items, _ = gs.build_benchmark(sources)
    sets['stress432'] = {
        'n': len(items),
        'truth': [it['kind'] == 'violation' for it in items],
        'text': [it['explanation'] for it in items],
        'evidence': [sources[it['source']][0] for it in items],
        'gate_note': 'gate-stress/summary.json benchmark.confusion',
    }

    # 2. blind60 (blind human sample of the 330 variant explanations)
    b = vg.blind_items(results, paper)
    sets['blind60'] = {
        'n': len(b), 'truth': [x['human'] for x in b],
        'text': [x['answer']['explanation'] for x in b],
        'evidence': [x['evidence'] for x in b],
        'gate_note': 'gate-stress/summary.json statistics.blind60.confusion',
    }

    # 3. taskb27 (SQLite Task B, independent blind annotator labels)
    rows = list(csv.DictReader((paper / 'annotation-round3/taskB-sqlite.csv').open(encoding='utf-8')))
    key = {x['id']: x for x in json.loads((paper / 'annotation-round3/taskB-key.json').read_text())}
    recs = [json.loads(x) for x in (results / 'domain-sqlite/records.jsonl').read_text().splitlines()
            if x.strip()]
    idx = {(r['model'], str(r['seed']), r.get('variant')): r for r in recs
           if r.get('status') == 'valid' and isinstance(r.get('answer'), dict)}
    truth, texts, evs = [], [], []
    for row in rows:
        k = key[row['id']]
        r = idx[(k['model'], str(k['seed']), 'full')]
        ans, ev, _allowed = vgh._ctx_answer(r)
        truth.append(row['contains_misstatement'].strip().lower() == 'yes')
        texts.append(ans['explanation'])
        evs.append(ev)
    sets['taskb27'] = {
        'n': len(rows), 'truth': truth, 'text': texts, 'evidence': evs,
        'gate_note': 'gate-stress/summary.json statistics.taskb27.confusion',
    }

    # 4. unseen38 (38 items of the 106 unseen set labeled blind by an author)
    k1 = json.loads((paper / 'annotation-blind-extension/extension_key.json').read_text())['sheet1']
    kb = {x['blind_id']: x for x in k1}
    sheet1 = list(csv.DictReader(
        (paper / 'annotation-blind-extension/sheet1_oos_and_iaa_completed.csv').open(encoding='utf-8-sig')))
    all106 = she.load_unseen106(results)
    by_idx = {f'U{it["idx"]:03d}': it for it in all106}
    un = [r for r in sheet1 if kb[r['blind_id']]['source_dataset'] == 'unseen_106']
    truth, texts, evs = [], [], []
    for r in un:
        it = by_idx[kb[r['blind_id']]['original_id']]
        truth.append(r['has_factual_error'].strip() == 'Y')
        texts.append(it['answer']['explanation'])
        evs.append(it['evidence'])
    sets['unseen38'] = {
        'n': len(un), 'truth': truth, 'text': texts, 'evidence': evs,
        'gate_note': 'blind-extension/summary.json unseen.confusion',
    }
    return sets


def gate_reference(results):
    """Frozen-gate confusion counts as committed in the result summaries."""
    results = Path(results)
    gs = json.loads((results / 'gate-stress/summary.json').read_text())
    ext = json.loads((results / 'blind-extension/summary.json').read_text())
    return {
        'stress432': gs['benchmark']['confusion'],
        'blind60': gs['statistics']['blind60']['confusion'],
        'taskb27': gs['statistics']['taskb27']['confusion'],
        'unseen38': ext['unseen']['confusion'],
    }


def evaluate(results=RES, paper=PAPER):
    sets = load_sets(results, paper)
    gate = gate_reference(results)
    out = {'datasets': {}, 'notes': {
        'baselines': 'number-only = flag if any number is absent from the evidence text/values; '
                     'keyword-only = fixed trigger-word list; lexical = AUROC of token Jaccard '
                     'similarity as a violation score (0.5 = chance)',
        'gate': 'from committed gate-stress and blind-extension summaries; no gate re-run'}}
    for name, s in sets.items():
        truth, texts, evs = s['truth'], s['text'], s['evidence']
        num = [number_only_flag(t, e) for t, e in zip(texts, evs)]
        kw = [keyword_only_flag(t) for t in texts]
        jac = [jaccard(t, evidence_text(e)) for t, e in zip(texts, evs)]
        gc = gate[name]
        gtp, gfp, gfn, gtn = gc['tp'], gc['fp'], gc['fn'], gc['tn']
        # metric values straight from the committed gate confusion counts
        gtpr = round(gtp / (gtp + gfn), 4) if gtp + gfn else None
        gfpr = round(gfp / (gfp + gtn), 4) if gfp + gtn else None
        gacc = round((gtp + gtn) / (gtp + gfp + gfn + gtn), 4)
        gf1 = round(2 * gtp / (2 * gtp + gfp + gfn), 4) if 2 * gtp + gfp + gfn else 0.0
        gkappa = kappa_from_confusion(gc)
        out['datasets'][name] = {
            'n': len(truth), 'positive': int(sum(truth)),
            'gate': {'confusion': gc, 'tpr': gtpr, 'fpr': gfpr, 'accuracy': gacc,
                     'kappa': gkappa, 'f1': gf1, 'source': s['gate_note']},
            'number_only': metrics(truth, num),
            'keyword_only': metrics(truth, kw),
            'lexical_jaccard': {'auroc': auroc(jac, truth),
                                'mean_positive': round(sum(j for j, t in zip(jac, truth) if t) / max(1, sum(truth)), 4),
                                'mean_negative': round(sum(j for j, t in zip(jac, truth) if not t) / max(1, len(truth) - sum(truth)), 4)},
        }
    return out


def tex_table(res):
    ds = ['stress432', 'blind60', 'taskb27', 'unseen38']
    names = {'stress432': 'Stress-432', 'blind60': 'Blind-60', 'taskb27': 'TaskB-27', 'unseen38': 'Unseen-38'}
    lines = [r'\begin{tabular}{@{}l' + 'rrr' * len(ds) + r'@{}}', r'\toprule',
             r'& ' + ' & '.join(r'\multicolumn{3}{c}{%s}' % names[d] for d in ds) + r' \\',
             r'\cmidrule(lr){2-4}\cmidrule(lr){5-7}\cmidrule(lr){8-10}\cmidrule(lr){11-13}',
             r'Method & ' + ' & '.join(['TPR & FPR & $\\kappa$'] * len(ds)) + r' \\', r'\midrule']
    rows = [('Frozen gate', 'gate'), ('Number-only', 'number_only'), ('Keyword-only', 'keyword_only')]
    for label, key in rows:
        cells = []
        for d in ds:
            m = res['datasets'][d][key]
            tpr = '--' if m['tpr'] is None else f"{100 * m['tpr']:.1f}"
            fpr = '--' if m['fpr'] is None else f"{100 * m['fpr']:.1f}"
            kap = f"{m['kappa']:.2f}"
            cells.append(f"{tpr} & {fpr} & {kap}")
        lines.append(f'{label} & ' + ' & '.join(cells) + r' \\')
    cells = []
    for d in ds:
        a = res['datasets'][d]['lexical_jaccard']['auroc']
        cells.append(r'\multicolumn{3}{c}{%s}' % ('--' if a is None else f'{a:.2f}'))
    lines.append(r'Lexical Jaccard (AUROC) & ' + ' & '.join(cells) + r' \\')
    lines += [r'\bottomrule', r'\end{tabular}']
    return '\n'.join(lines) + '\n'


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest='cmd', required=True)
    e = sub.add_parser('evaluate', help='compute the trivial baselines from saved data')
    e.add_argument('--results', type=Path, default=RES)
    e.add_argument('--paper', type=Path, default=PAPER)
    e.add_argument('--out', type=Path, default=HERE / 'results/gate-baselines')
    e.add_argument('--tex', type=Path, default=None)
    a = ap.parse_args()
    res = evaluate(a.results, a.paper)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / 'summary.json').write_text(json.dumps(res, indent=2, ensure_ascii=False) + '\n')
    if a.tex:
        Path(a.tex).write_text(tex_table(res))
    for d, v in res['datasets'].items():
        print(f"{d}: n={v['n']} pos={v['positive']}  gate kappa={v['gate']['kappa']:.3f} "
              f"num kappa={v['number_only']['kappa']:.3f} kw kappa={v['keyword_only']['kappa']:.3f} "
              f"AUROC(jac)={v['lexical_jaccard']['auroc']}")


if __name__ == '__main__':
    main()
