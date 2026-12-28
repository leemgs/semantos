#!/usr/bin/env python3
"""Repair versus abstain/flag-only deployment modes of the frozen verifier gate.

The verifier gate of ``verifier_gate.py`` has two possible deployment policies.

* **Repair mode** (the evaluation reported in Appendix U): a flagged rationale is
  edited with the evidence-derived replacements stored on the flags, re-checked,
  and served if the re-check is clean; a flagged rationale whose repair still
  fails (an unsupported decimal number) is blocked, and passed rationales are
  served unchanged.  No decision is ever edited.
* **Abstain / flag-only mode**: no text is edited.  A rationale the gate passes
  is served as written; every rationale the gate flags is withheld and flagged
  for human review.  The optional strict variants also withhold rationales that
  end mid-sentence (the gate's ``abstain`` marker) and, in the strictest
  variant, one-sided citation lists (the gate's coverage channel).

The script evaluates both policies with the *same frozen* rule module: the
SHA-256 of ``verifier_gate.py`` is compared with the baseline hash recorded in
``gate_stress_audit.py`` before and after the run; no rule, threshold or
template is changed, and no model is called.

Labelled sets (no tuning on any of them):

1. Blind 60 variant explanations (one independent blind human annotator).
2. SQLite Task B, 27 full explanations, first independent blind annotator.
3. SQLite Task B, same 27, second blind reading (an author).
4. Unseen 38 held-out explanations, second blind reading (an author).
5. The 27 distinct full-context explanations with author-verified claim labels.
6. The code-frozen 432-statement stress benchmark (labels by construction).
7. Pooled human-labelled sets (125 items; primary and second-reading variants).
8. Task B union-of-raters worst case (an item counts as misstated if either
   reading flags it).

Operational coverage is also computed on the stored explanation corpora
(330 variants, 431 held-out, 106 unseen, 113 main-audit conditions, 20
reasoning toggles, the 853 unique natural explanations, and the 432 stress
statements).

For every labelled set the script reports the shared detection operating point
(confusion, recall, precision/PPV, false-flag rate, F1, accuracy, Cohen's
kappa) with Wilson and Clopper-Pearson 95% intervals, and for each deployment
mode the coverage and the served-item risk with exact one-sided and two-sided
risk bounds.  The only human evidence on repaired text (the 28-pair blind
reader study) and the independent consistency audit of repairs are carried in
so that the repair-mode residual risk is not overstated.

    python3 gate_mode_evaluation.py evaluate --out results/gate-modes \\
        --tex ../../paper/gate-modes.tex --corpus-tex ../../paper/gate-modes-corpus.tex
"""
import argparse
import collections
import csv
import hashlib
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import verifier_gate as vg  # noqa: E402
import verifier_gate_heldout as vgh  # noqa: E402
import gate_stress_audit as gsa  # noqa: E402
import score_human_blind_extension as shb  # noqa: E402
import model_crosscheck as mc  # noqa: E402
import blind_round3 as b3  # noqa: E402
import claim_review_agreement as cra  # noqa: E402
import assigned_choice as ac  # noqa: E402
import repair_consistency_audit as rca  # noqa: E402

RES = HERE / 'results'
PAPER = HERE.parent.parent / 'paper'

Z90 = 1.6448536269514722
Z95 = 1.959963984540054
FROZEN_VERIFIER_GATE_SHA256 = gsa.FROZEN_VERIFIER_GATE_SHA256
BASELINE_COMMIT = gsa.BASELINE_COMMIT


# ---------------------------------------------------------------------------
# Exact binomial helpers (same conventions as the other gate scripts)
# ---------------------------------------------------------------------------
def _r4(x):
    return None if x is None else round(float(x), 4)


def _sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _wilson(k, n, z=Z95):
    if n <= 0:
        return [0.0, 0.0, 0.0]
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [round(p, 4), round(max(0.0, centre - half), 4), round(min(1.0, centre + half), 4)]


def _binom_cdf(k, n, p):
    if k < 0:
        return 0.0
    if k >= n:
        return 1.0
    if p <= 0:
        return 1.0
    if p >= 1:
        return 0.0
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))


def _cp_ci(k, n, alpha=0.05):
    """Clopper-Pearson exact two-sided 1-alpha binomial interval (bisection)."""
    if n <= 0:
        return [0.0, 0.0]

    def solve(target, upper):
        lo, hi = 0.0, 1.0
        for _ in range(100):
            mid = (lo + hi) / 2
            val = (1.0 - _binom_cdf(k - 1, n, mid)) if upper else _binom_cdf(k, n, mid)
            if (upper and val < target) or ((not upper) and val > target):
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2

    lo = 0.0 if k == 0 else solve(alpha / 2, True)
    hi = 1.0 if k == n else solve(alpha / 2, False)
    return [round(lo, 4), round(hi, 4)]


def _cp_upper_onesided(k, n, alpha=0.05):
    """Clopper-Pearson exact one-sided 1-alpha upper bound on a binomial rate."""
    if n <= 0:
        return 1.0
    if k >= n:
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(100):
        mid = (lo + hi) / 2
        # P(X <= k; n, mid) = alpha at the upper bound
        if _binom_cdf(k, n, mid) > alpha:
            lo = mid
        else:
            hi = mid
    return round((lo + hi) / 2, 4)


def _confusion(truth, pred):
    return {
        'tp': sum(bool(t) and bool(p) for t, p in zip(truth, pred)),
        'fp': sum((not t) and bool(p) for t, p in zip(truth, pred)),
        'fn': sum(bool(t) and (not p) for t, p in zip(truth, pred)),
        'tn': sum((not t) and (not p) for t, p in zip(truth, pred)),
    }


def _kappa(truth, pred):
    n = len(truth)
    if not n:
        return None
    po = sum(bool(a) == bool(b) for a, b in zip(truth, pred)) / n
    pa = sum(bool(a) for a in truth) / n
    pb = sum(bool(b) for b in pred) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return round((po - pe) / (1 - pe), 4) if pe < 1 else 1.0


def _rate(k, n):
    """Rate with Wilson and Clopper-Pearson 95% intervals and exact upper bounds."""
    return {
        'k': k, 'n': n,
        'rate': _r4(k / n) if n else None,
        'wilson95': _wilson(k, n) if n else None,
        'cp95': _cp_ci(k, n) if n else None,
        'cp_upper_95_two_sided': (_cp_ci(k, n)[1] if n else None),
        'cp_upper_95_one_sided': (_cp_upper_onesided(k, n, 0.05) if n else None),
        'cp_upper_90_one_sided': (_cp_upper_onesided(k, n, 0.10) if n else None),
    }


def _detection(truth, pred):
    c = _confusion(truth, pred)
    tp, fp, fn, tn = c['tp'], c['fp'], c['fn'], c['tn']
    n = len(truth)
    f1_den = 2 * tp + fp + fn
    return {
        'n': n, 'positive': tp + fn, 'flagged': tp + fp, 'confusion': c,
        'recall': _rate(tp, tp + fn),
        'precision_ppv': _rate(tp, tp + fp),
        'false_flag_rate': _rate(fp, fp + tn),
        'f1': _r4(2 * tp / f1_den) if f1_den else None,
        'accuracy': _rate(tp + tn, n),
        'kappa': _kappa(truth, pred),
    }


# ---------------------------------------------------------------------------
# Per-item operating point and the two deployment modes
# ---------------------------------------------------------------------------
def _gate_item(answer, evidence, allowed):
    """Run the frozen gate once and keep only the fields the mode analysis needs."""
    g = vg.gate_answer(answer, evidence, allowed)
    flagged = bool(g['flags'])
    return {
        'flagged': flagged,
        'incomplete': bool(g['incomplete']),
        'blocked': bool(g['remaining']),
        'repaired_clean': flagged and not bool(g['remaining']),
        'coverage_flag': bool(g['coverage']),
        'rules': list(g['flagged_rules']),
        'decision_unchanged': g['repaired_answer']['config'] == answer.get('config'),
        'explanation': answer.get('explanation', ''),
    }


def _serve_abstain(items, with_incomplete=False, with_citation=False):
    served, errors = 0, 0
    for it in items:
        if it['flagged']:
            continue
        if with_incomplete and it['incomplete']:
            continue
        if with_citation and it['coverage_flag']:
            continue
        served += 1
        if it.get('truth'):
            errors += 1
    return served, errors


def _mode_block(items):
    """Detection statistics and both deployment modes for one labelled set."""
    truth = [bool(it['truth']) for it in items]
    pred = [it['flagged'] for it in items]
    det = _detection(truth, pred)
    n = len(items)
    flagged = det['flagged']
    fn = det['confusion']['fn']
    tp = det['confusion']['tp']
    fp = det['confusion']['fp']
    tn = det['confusion']['tn']

    served, errors = _serve_abstain(items)
    served_strict, errors_strict = _serve_abstain(items, with_incomplete=True)
    served_strict_cov, errors_strict_cov = _serve_abstain(items, with_incomplete=True, with_citation=True)

    blocked = sum(it['blocked'] for it in items)
    repaired_clean = sum(it['repaired_clean'] for it in items)
    decision_unchanged = sum(it['decision_unchanged'] for it in items)

    abstain = {
        'served': served, 'coverage': _r4(served / n),
        'flagged_for_review': flagged, 'review_share': _r4(flagged / n),
        'served_misstated': errors,
        'served_error_rate': _rate(errors, served),
        'withhold_incomplete': {
            'served': served_strict, 'coverage': _r4(served_strict / n),
            'served_misstated': errors_strict,
            'served_error_rate': _rate(errors_strict, served_strict),
        },
        'withhold_incomplete_and_citations': {
            'served': served_strict_cov, 'coverage': _r4(served_strict_cov / n),
            'served_misstated': errors_strict_cov,
            'served_error_rate': _rate(errors_strict_cov, served_strict_cov),
        },
    }
    repair = {
        'served': n - blocked, 'coverage': _r4((n - blocked) / n),
        'passed': n - flagged, 'flagged': flagged,
        'repaired_clean': repaired_clean, 'blocked': blocked,
        'repaired_clean_share_of_flagged': _r4(repaired_clean / flagged) if flagged else None,
        'decision_unchanged': decision_unchanged,
        'decision_unchanged_share': _r4(decision_unchanged / n),
    }
    return {
        'n': n, 'positive': det['positive'],
        'confusion': det['confusion'],
        'detection': det,
        'abstain': abstain,
        'repair': repair,
    }


def _corpus_block(items):
    """Operational counts of one stored corpus (no human labels needed)."""
    n = len(items)
    flagged = sum(it['flagged'] for it in items)
    incomplete = sum(it['incomplete'] for it in items)
    blocked = sum(it['blocked'] for it in items)
    repaired_clean = sum(it['repaired_clean'] for it in items)
    cov_flagged = sum(it['coverage_flag'] for it in items)
    served = n - flagged
    served_strict = sum(1 for it in items if not it['flagged'] and not it['incomplete'])
    served_strict_cov = sum(1 for it in items
                            if not it['flagged'] and not it['incomplete'] and not it['coverage_flag'])
    return {
        'n': n, 'flagged': flagged, 'pass_rate': _r4(served / n) if n else None,
        'incomplete': incomplete, 'coverage_flagged': cov_flagged,
        'abstain': {
            'served': served, 'coverage': _r4(served / n),
        },
        'abstain_withhold_incomplete': {
            'served': served_strict, 'coverage': _r4(served_strict / n),
        },
        'abstain_withhold_incomplete_and_citations': {
            'served': served_strict_cov, 'coverage': _r4(served_strict_cov / n),
        },
        'repair': {
            'served': n - blocked, 'coverage': _r4((n - blocked) / n),
            'repaired_clean': repaired_clean, 'blocked': blocked,
            'repaired_clean_share_of_flagged': _r4(repaired_clean / flagged) if flagged else None,
        },
        'decision_unchanged': sum(it['decision_unchanged'] for it in items),
    }


# ---------------------------------------------------------------------------
# Labelled sets
# ---------------------------------------------------------------------------
def load_blind60():
    items = []
    for it in vg.blind_items(RES, PAPER):
        g = _gate_item(it['answer'], it['evidence'], it['allowed'])
        g['id'] = it['id']
        g['truth'] = bool(it['human'])
        items.append(g)
    return items


def _taskb_records():
    rows = list(csv.DictReader((PAPER / 'annotation-round3/taskB-sqlite.csv').open(encoding='utf-8')))
    key = {x['id']: x for x in json.loads((PAPER / 'annotation-round3/taskB-key.json').read_text())}
    recs = [json.loads(x) for x in (RES / 'domain-sqlite/records.jsonl').read_text().splitlines() if x.strip()]
    idx = {(r['model'], str(r['seed']), r.get('variant')): r for r in recs
           if r.get('status') == 'valid' and isinstance(r.get('answer'), dict)}
    out = []
    for row in rows:
        k = key[row['id']]
        r = idx[(k['model'], str(k['seed']), 'full')]
        ans, ev, allowed = vgh._ctx_answer(r)
        out.append({'id': row['id'], 'row': row, 'answer': ans, 'evidence': ev, 'allowed': allowed})
    return out


def load_taskb_first():
    items = []
    for x in _taskb_records():
        g = _gate_item(x['answer'], x['evidence'], x['allowed'])
        g['id'] = x['id']
        g['truth'] = x['row']['contains_misstatement'].strip().lower() == 'yes'
        items.append(g)
    return items


def _sheet1_and_key():
    keydata = json.loads((PAPER / 'annotation-blind-extension/extension_key.json').read_text())
    rows = list(csv.DictReader((PAPER / 'annotation-blind-extension/sheet1_oos_and_iaa_completed.csv')
                               .open(encoding='utf-8-sig')))
    kby = {x['blind_id']: x for x in keydata['sheet1']}
    return rows, kby


def load_taskb_second():
    rows, kby = _sheet1_and_key()
    second = {kby[r['blind_id']]['original_id']: r['has_factual_error'].strip() == 'Y'
              for r in rows if kby[r['blind_id']]['source_dataset'] == 'sqlite_taskb'}
    items = []
    for x in _taskb_records():
        g = _gate_item(x['answer'], x['evidence'], x['allowed'])
        g['id'] = x['id']
        g['truth'] = second[x['id']]
        items.append(g)
    return items


def load_unseen38():
    rows, kby = _sheet1_and_key()
    all106 = shb.load_unseen106(RES)
    by_idx = {f'U{it["idx"]:03d}': it for it in all106}
    second = {r['blind_id']: r['has_factual_error'].strip() == 'Y' for r in rows}
    items = []
    for r in rows:
        k = kby[r['blind_id']]
        if k['source_dataset'] != 'unseen_106':
            continue
        it = by_idx[k['original_id']]
        g = _gate_item(it['answer'], it['evidence'], it['allowed'])
        g['id'] = r['blind_id']
        g['original_id'] = k['original_id']
        g['truth'] = second[r['blind_id']]
        items.append(g)
    return items


def load_full27_verified():
    """27 distinct full-context explanations with author-verified claim labels."""
    old_res, old_audit, old_here = b3.RES, b3.AUDIT, cra.HERE
    b3.RES = RES
    b3.AUDIT = RES / 'model-audit-summary/claim-audit.json'
    cra.HERE = HERE
    try:
        expls = b3.explanations()
        claim_rows = b3.audited_claims(expls)
    finally:
        b3.RES, b3.AUDIT, cra.HERE = old_res, old_audit, old_here
    full_rec = {}
    for name, d in cra.DIRS.items():
        for r in json.loads((RES / f'model-audit-{d}/records.json').read_text()):
            if r.get('variant') == 'full' and r.get('status') == 'valid':
                full_rec.setdefault((name, r['answer']['explanation']), r)
    by_expl = collections.defaultdict(list)
    for row in claim_rows:
        for eid in row['expl']:
            by_expl[eid].append(row)
    items = []
    for e in expls:
        r = full_rec.get((e['model'], e['text']))
        if r is None:
            recs = json.loads((RES / f"model-audit-{cra.DIRS[e['model']]}/records.json").read_text())
            r = next(x for x in recs if x.get('variant') == 'full' and x.get('seed') == e['seed']
                     and x.get('status') == 'valid')
        ans, ev, allowed = vg._answer_context(r)
        g = _gate_item(ans, ev, allowed)
        cs = by_expl.get(e['id'], [])
        g['id'] = e['id']
        g['truth'] = any(c['verdict'] != 'correct' and c['verdict'] != 'partly wrong' for c in cs)
        g['model'] = e['model']
        items.append(g)
    return items


def load_stress432():
    sources = gsa.load_benchmark_sources(RES)
    items, _ = gsa.build_benchmark(sources)
    out = []
    for it in items:
        ev, allowed = sources[it['source']]
        ans = {'config': it['config'], 'cited_ids': it['cited_ids'], 'explanation': it['explanation']}
        g = _gate_item(ans, ev, allowed)
        g['id'] = it['id']
        g['truth'] = it['kind'] == 'violation'
        g['family'] = it['family']
        out.append(g)
    return out


# ---------------------------------------------------------------------------
# Stored corpora (operational coverage; no human labels needed)
# ---------------------------------------------------------------------------
def load_heldout431():
    """431 held-out answers (27 labelled Task B + 404 unlabelled)."""
    # Reuse the same per-item construction as the held-out evaluation but keep
    # the explanation text so the unique-natural corpus can be deduplicated.
    items = []

    def add_records(recs, prefix, context_fn=None):
        for r in recs:
            if r.get('status') != 'valid' or not isinstance(r.get('answer'), dict):
                continue
            if context_fn is not None:
                ev, allowed = context_fn(r)
            else:
                _, ev, allowed = vgh._ctx_answer(r)
            g = _gate_item(r['answer'], ev, allowed)
            g['id'] = prefix
            g['evidence'] = ev
            g['allowed'] = allowed
            items.append(g)

    def load(name):
        return [json.loads(x) for x in (RES / name / 'records.jsonl').read_text().splitlines() if x.strip()]

    for name in ('evidence-instances', 'text-evidence-models', 'text-evidence-controls'):
        add_records(load(name), name)
    actx = ac.context()
    add_records(load('assigned-choice'), 'assigned-choice',
                context_fn=lambda r: (actx['evidence'], actx['allowed_configs']))
    for x in _taskb_records():
        g = _gate_item(x['answer'], x['evidence'], x['allowed'])
        g['id'] = f"taskb-{x['id']}"
        g['truth'] = x['row']['contains_misstatement'].strip().lower() == 'yes'
        g['evidence'] = x['evidence']
        g['allowed'] = x['allowed']
        items.append(g)
    return items


def load_variants330():
    items330, _ = mc.explanation_items()
    recs = vg._records(RES)
    ans_index = collections.defaultdict(list)
    for src in ('robustness', 'mitigation', 'text', 'nopref'):
        for r in recs.get(src, []):
            if vg._valid(r):
                ans, ev, allowed = vg._answer_context(r)
                ans_index[(src, ans.get('explanation'))].append((r, ans, ev, allowed))
    out = []
    for it in items330:
        cand = ans_index.get((it['source'], it['explanation']))
        if not cand:
            continue
        _, ans, ev, allowed = cand[0]
        g = _gate_item(ans, ev, allowed)
        g['id'] = it['id']
        g['evidence'] = ev
        g['allowed'] = allowed
        out.append(g)
    return out


def load_unseen106():
    out = []
    for it in shb.load_unseen106(RES):
        g = _gate_item(it['answer'], it['evidence'], it['allowed'])
        g['id'] = f"U{it['idx']:03d}"
        g['evidence'] = it['evidence']
        g['allowed'] = it['allowed']
        out.append(g)
    return out


def load_main113_and_reasoning20():
    """The 113 distinct main-audit conditions and the 20 reasoning toggles."""
    dirs = [('Qwen2.5-7B', 'qwen2.5-7b'), ('Llama-3.1-8B', 'llama3.1-8b'),
            ('Qwen2.5-14B', 'qwen2.5-14b'), ('Phi-4', 'phi-4'),
            ('Llama-3.3-70B', 'api-llama3.3-70b'), ('Qwen3-235B', 'api-qwen3-235b'),
            ('DeepSeek-V3.2', 'api-deepseek-v3.2'),
            ('Nemotron-3-Ultra-550B', 'api-nemotron3-ultra-550b'),
            ('Gemini-3.8-Flash', 'api-gemini-3.8-flash'),
            ('Gemini-3.1-Pro', 'api-gemini-3.1-pro')]
    seen, main = set(), []
    for name, d in dirs:
        for r in json.loads((RES / f'model-audit-{d}/records.json').read_text()):
            if r.get('status') != 'valid' or not isinstance(r.get('answer'), dict):
                continue
            if r.get('variant') == 'model_only':
                continue
            ctx = json.loads(r['prompt'])
            ev = ctx.get('evidence', [])
            allowed = ctx.get('allowed_configs', [])
            key = (hashlib.sha256(json.dumps(ev, sort_keys=True).encode()).hexdigest(),
                   r['answer'].get('explanation'))
            if key in seen:
                continue
            seen.add(key)
            g = _gate_item(r['answer'], ev, allowed)
            g['id'] = f'main-{len(main)}'
            g['evidence'] = ev
            g['allowed'] = allowed
            main.append(g)
    reasoning = []
    for line in (RES / 'reasoning-models/records.jsonl').read_text().splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        if r.get('status') != 'valid' or not isinstance(r.get('answer'), dict):
            continue
        ctx = json.loads(r['prompt'])
        g = _gate_item(r['answer'], ctx.get('evidence', []), ctx.get('allowed_configs', []))
        g['id'] = f'reasoning-{len(reasoning)}'
        g['evidence'] = ctx.get('evidence', [])
        g['allowed'] = ctx.get('allowed_configs', [])
        reasoning.append(g)
    return main, reasoning


def _unique_by_evidence_and_text(items):
    seen = {}
    for it in items:
        ev_hash = hashlib.sha256(json.dumps(it['evidence'], sort_keys=True).encode()).hexdigest()
        key = (ev_hash, it['explanation'])
        if key not in seen:
            seen[key] = it
    return list(seen.values())


# ---------------------------------------------------------------------------
# Repair-mode human evidence and worst-case bounds
# ---------------------------------------------------------------------------
def repair_quality(blind_extension, repair_consistency):
    rd = blind_extension['reader_eval']['overall']
    issue_rep = rd['any_awkward_or_false_claim']['repaired']
    issue_orig = rd['any_awkward_or_false_claim']['original']
    n_pairs = rd['n']
    return {
        'reader_eval': {
            'n_pairs': n_pairs,
            'rater': 'one author, blinded to key/gate/earlier labels (Appendix U.1)',
            'prefer_repair_faithful': {
                'k': rd['more_faithful']['repaired'], 'n': n_pairs,
                'rate': _r4(rd['more_faithful']['repaired'] / n_pairs),
                'cp95': _cp_ci(rd['more_faithful']['repaired'], n_pairs),
                'sign_p': rd['more_faithful']['sign_p'],
            },
            'repaired_has_awkward_or_false_claim': {
                'k': issue_rep, 'n': n_pairs,
                'rate': _r4(issue_rep / n_pairs), 'cp95': _cp_ci(issue_rep, n_pairs),
                'wilson95': _wilson(issue_rep, n_pairs),
            },
            'original_has_awkward_or_false_claim': {
                'k': issue_orig, 'n': n_pairs,
                'rate': _r4(issue_orig / n_pairs), 'cp95': _cp_ci(issue_orig, n_pairs),
            },
            'by_category': {
                k: {
                    'n': v['n'],
                    'preferred_faithful': v['more_faithful']['repaired'],
                    'issue_repaired': v['any_awkward_or_false_claim']['repaired'],
                }
                for k, v in blind_extension['reader_eval']['by_category'].items()
            },
        },
        'consistency_audit': {
            'natural_unique_repaired_clean': repair_consistency['unique_natural']['clean_pairs'],
            'natural_unique_residual': repair_consistency['unique_natural']['clean_post_any'],
            'natural_unique_residual_rate': _rate(repair_consistency['unique_natural']['clean_post_any'],
                                                   repair_consistency['unique_natural']['clean_pairs']),
            'all_repaired_clean': repair_consistency['all_with_benchmark']['clean_pairs'],
            'all_residual': repair_consistency['all_with_benchmark']['clean_post_any'],
            'all_residual_rate': _rate(repair_consistency['all_with_benchmark']['clean_post_any'],
                                       repair_consistency['all_with_benchmark']['clean_pairs']),
            'all_blocked': repair_consistency['all_with_benchmark']['blocked_pairs'],
            'human_labelled_negatives_flagged': repair_consistency['over_correction']['human_labeled_negatives_flagged'],
            'human_labelled_negatives': repair_consistency['over_correction']['human_labeled_negatives'],
            'benchmark_clean_flagged': repair_consistency['over_correction']['benchmark_clean_flagged'],
            'benchmark_clean': repair_consistency['over_correction']['benchmark_clean'],
            'checks': repair_consistency['auditor']['checks'],
        },
    }


# ---------------------------------------------------------------------------
# Evaluate everything
# ---------------------------------------------------------------------------
def evaluate(results=RES, paper=PAPER):
    global RES, PAPER
    RES, PAPER = Path(results), Path(paper)
    sha_before = _sha256_file(HERE / 'verifier_gate.py')
    if sha_before != FROZEN_VERIFIER_GATE_SHA256:
        raise RuntimeError('verifier_gate.py is not the frozen baseline')

    blind60 = load_blind60()
    taskb_first = load_taskb_first()
    taskb_second = load_taskb_second()
    unseen38 = load_unseen38()
    full27 = load_full27_verified()
    stress432 = load_stress432()

    # union-of-raters worst case on Task B: misstated if either blind reading says so
    first_by_id = {it['id']: it['truth'] for it in taskb_first}
    taskb_union = [dict(it, truth=(it['truth'] or first_by_id[it['id']])) for it in taskb_second]

    # pooled human-labelled sets: blind 60 (60) + Task B (27) + unseen 38 (38) = 125
    pooled_primary = [dict(it, set='blind60') for it in blind60] + \
                     [dict(it, set='taskb_first') for it in taskb_first] + \
                     [dict(it, set='unseen38') for it in unseen38]
    pooled_second = [dict(it, set='blind60') for it in blind60] + \
                    [dict(it, set='taskb_second') for it in taskb_second] + \
                    [dict(it, set='unseen38') for it in unseen38]

    sets = {
        'blind60': _mode_block(blind60),
        'sqlite_taskb_first': _mode_block(taskb_first),
        'sqlite_taskb_second': _mode_block(taskb_second),
        'unseen38': _mode_block(unseen38),
        'full27_verified': _mode_block(full27),
        'stress432': _mode_block(stress432),
        'taskb27_union_rater': _mode_block(taskb_union),
        'pooled_human_primary': _mode_block(pooled_primary),
        'pooled_human_second': _mode_block(pooled_second),
    }

    # sanity checks against the existing frozen-gate summaries
    if sets['blind60']['confusion'] != {'tp': 30, 'fp': 3, 'fn': 0, 'tn': 27}:
        raise RuntimeError(f"blind 60 confusion drifted: {sets['blind60']['confusion']}")
    if sets['sqlite_taskb_first']['confusion'] != {'tp': 14, 'fp': 1, 'fn': 0, 'tn': 12}:
        raise RuntimeError(f"Task B first confusion drifted: {sets['sqlite_taskb_first']['confusion']}")
    if sets['sqlite_taskb_second']['confusion'] != {'tp': 12, 'fp': 3, 'fn': 7, 'tn': 5}:
        raise RuntimeError(f"Task B second confusion drifted: {sets['sqlite_taskb_second']['confusion']}")
    if sets['unseen38']['confusion'] != {'tp': 22, 'fp': 2, 'fn': 4, 'tn': 10}:
        raise RuntimeError(f"unseen 38 confusion drifted: {sets['unseen38']['confusion']}")
    if sets['stress432']['confusion'] != {'tp': 192, 'fp': 11, 'fn': 24, 'tn': 205}:
        raise RuntimeError(f"stress 432 confusion drifted: {sets['stress432']['confusion']}")
    if sets['full27_verified']['confusion'] != {'tp': 25, 'fp': 0, 'fn': 0, 'tn': 2}:
        raise RuntimeError(f"full 27 confusion drifted: {sets['full27_verified']['confusion']}")

    # per-family detail of the stress benchmark under flag-only mode
    stress_fn_families = collections.Counter(it['family'] for it in stress432
                                             if it['truth'] and not it['flagged'])
    literal = [it for it in stress432 if not (it['truth'] and it['family'] == 'comparison_paraphrase')]
    lit_served, lit_err = _serve_abstain(literal)
    stress_detail = {
        'fn_by_family': dict(stress_fn_families),
        'literal_grammar_served': lit_served,
        'literal_grammar_served_misstated': lit_err,
        'literal_grammar_served_error_rate': _rate(lit_err, lit_served),
    }

    # corpus-level operational coverage
    variants330 = load_variants330()
    heldout431 = load_heldout431()
    unseen106 = load_unseen106()
    main113, reasoning20 = load_main113_and_reasoning20()
    unique_natural = _unique_by_evidence_and_text(
        variants330 + heldout431 + main113 + reasoning20)
    corpora = {
        'variants330': _corpus_block(variants330),
        'heldout431': _corpus_block(heldout431),
        'unseen106': _corpus_block(unseen106),
        'main_audit113': _corpus_block(main113),
        'reasoning20': _corpus_block(reasoning20),
        'unique_natural853': _corpus_block(unique_natural),
        'stress432': _corpus_block(stress432),
    }
    if corpora['unique_natural853']['n'] != 853:
        raise RuntimeError(f"unique natural corpus drifted: {corpora['unique_natural853']['n']}")

    be = json.loads((RES / 'blind-extension/summary.json').read_text())
    rc = json.loads((RES / 'repair-consistency/summary.json').read_text())
    rq = repair_quality(be, rc)

    # worst-case risk bounds under flag-only deployment
    prim = sets['pooled_human_primary']['abstain']
    sec = sets['pooled_human_second']['abstain']
    worst = {
        'pooled_primary_served_error': prim['served_error_rate'],
        'pooled_second_served_error': sec['served_error_rate'],
        'taskb_union_rater_served_error': sets['taskb27_union_rater']['abstain']['served_error_rate'],
        'unseen38_served_error': sets['unseen38']['abstain']['served_error_rate'],
        'blind60_served_error': sets['blind60']['abstain']['served_error_rate'],
        'taskb_first_served_error': sets['sqlite_taskb_first']['abstain']['served_error_rate'],
        'taskb_second_served_error': sets['sqlite_taskb_second']['abstain']['served_error_rate'],
        'stress432_served_error': sets['stress432']['abstain']['served_error_rate'],
        'stress432_literal_served_error': stress_detail['literal_grammar_served_error_rate'],
        'repair_human_issue_rate': rq['reader_eval']['repaired_has_awkward_or_false_claim'],
        'repair_consistency_residual': rq['consistency_audit']['all_residual_rate'],
    }

    sha_after = _sha256_file(HERE / 'verifier_gate.py')
    if sha_after != FROZEN_VERIFIER_GATE_SHA256:
        raise RuntimeError('verifier_gate.py changed during the evaluation')

    return {
        'frozen': {
            'verifier_gate_sha256_before': sha_before,
            'verifier_gate_sha256_after': sha_after,
            'unchanged': sha_before == sha_after == FROZEN_VERIFIER_GATE_SHA256,
            'baseline_commit': BASELINE_COMMIT,
            'no_model_call': True,
        },
        'definitions': {
            'repair_mode': ('flagged rationale -> deterministic evidence-derived edit -> re-check; '
                            'served if clean, blocked otherwise; passed rationales served as written; '
                            'decision never edited'),
            'abstain_flag_only': ('flagged rationale withheld and flagged for human review; '
                                  'gate-passed rationales served unedited'),
            'abstain_strict': ('also withholds rationales ending mid-sentence (gate abstain marker)'),
            'abstain_strictest': ('also withholds one-sided citation lists (gate coverage channel)'),
            'risk_bound': ('95% Clopper-Pearson exact upper bound on the human misstatement rate '
                           'among automatically served explanations'),
        },
        'sets': sets,
        'stress432_detail': stress_detail,
        'corpora': corpora,
        'repair_quality': rq,
        'worst_case': worst,
    }


# ---------------------------------------------------------------------------
# LaTeX tables
# ---------------------------------------------------------------------------
def _pct(x, nd=1):
    return f'{100 * x:.{nd}f}\\%'


def _ci_pair(lo, hi, nd=1):
    return f'{100 * lo:.{nd}f}--{100 * hi:.{nd}f}'


SET_LABELS = [
    ('blind60', 'Blind 60 (variant)'),
    ('sqlite_taskb_first', 'Task B 27, blind rater 1'),
    ('sqlite_taskb_second', 'Task B 27, rater 2 (author)'),
    ('unseen38', 'Unseen 38, author reading'),
    ('full27_verified', 'Full-context 27, verified'),
    ('stress432', 'Stress 432 (constructed)'),
    ('taskb27_union_rater', 'Task B 27, union of raters'),
    ('pooled_human_primary', 'Pooled 125 (primary)'),
    ('pooled_human_second', 'Pooled 125 (rater 2)'),
]


def write_tex(res, path):
    lines = [
        r'\begin{tabular}{@{}lrrrrrrr@{}}',
        r'\toprule',
        r'\textbf{Labelled set (shared detection)} & $n$ & Pos. & TP/FP/FN/TN & Recall [CP 95\%] & PPV [CP 95\%] & FPR [CP 95\%] & $F_1$ \\',
        r'\midrule',
    ]
    for key, label in SET_LABELS:
        s = res['sets'][key]
        d = s['detection']
        c = s['confusion']
        rec = d['recall']['cp95']
        ppv = d['precision_ppv']['cp95']
        fpr = d['false_flag_rate']['cp95']

        def fmt(v, ci):
            if v is None or ci is None:
                return '--'
            return f'{100 * v:.1f}\\% [{_ci_pair(ci[0], ci[1])}]'
        lines.append(f"{label} & {s['n']} & {s['positive']} & "
                     f"{c['tp']}/{c['fp']}/{c['fn']}/{c['tn']} & "
                     f"{fmt(d['recall']['rate'], rec)} & {fmt(d['precision_ppv']['rate'], ppv)} & "
                     f"{fmt(d['false_flag_rate']['rate'], fpr)} & "
                     f"{(d['f1'] if d['f1'] is not None else 0):.2f} \\\\")
    lines += [
        r'\bottomrule',
        r'\end{tabular}',
    ]
    Path(path).write_text('\n'.join(lines) + '\n')

    # second table: mode comparison
    lines2 = [
        r'\begin{tabular}{@{}lrrrrrr@{}}',
        r'\toprule',
        r'\textbf{Labelled set} & \multicolumn{3}{c}{\textbf{Abstain / flag-only (no edits)}} & '
        r'\multicolumn{3}{c}{\textbf{Repair mode (edit, re-check)}} \\',
        r'\cmidrule(lr){2-4}\cmidrule(lr){5-7}',
        r' & Served & Cov. & Misstated among served [CP 95\%] & Served & Cov. & Repaired / blocked \\',
        r'\midrule',
    ]
    for key, label in SET_LABELS:
        s = res['sets'][key]
        a = s['abstain']
        r = s['repair']
        er = a['served_error_rate']
        if a['served'] == 0:
            err = '--'
        else:
            err = (f"{a['served_misstated']}/{a['served']} = {100 * er['rate']:.1f}\\% "
                   f"[{_ci_pair(er['cp95'][0], er['cp95'][1])}]")
        lines2.append(
            f"{label} & {a['served']}/{s['n']} & {100 * a['coverage']:.1f}\\% & {err} & "
            f"{r['served']}/{s['n']} & {100 * r['coverage']:.1f}\\% & "
            f"{r['repaired_clean']}/{r['blocked']} \\\\")
    lines2 += [r'\bottomrule', r'\end{tabular}']
    p2 = Path(path).with_name(Path(path).stem + '-deploy.tex')
    p2.write_text('\n'.join(lines2) + '\n')
    return [Path(path), p2]


def write_corpus_tex(res, path):
    rows = [
        ('variants330', 'Variant explanations', 330),
        ('heldout431', 'Held-out answers', 431),
        ('unseen106', 'Unseen 106', 106),
        ('main_audit113', 'Main-audit conditions', 113),
        ('reasoning20', 'Reasoning toggles', 20),
        ('unique_natural853', 'Unique natural total', 853),
        ('stress432', 'Stress 432 (constructed)', 432),
    ]
    lines = [
        r'\begin{tabular}{@{}lrrrrrr@{}}',
        r'\toprule',
        r'\textbf{Stored corpus} & $n$ & Flagged & Flag-only served & '
        r'+ incomplete & + citations & Repair served \\',
        r'\midrule',
    ]
    for key, label, _ in rows:
        c = res['corpora'][key]
        lines.append(
            f"{label} & {c['n']} & {c['flagged']} & "
            f"{c['abstain']['served']} ({100 * c['abstain']['coverage']:.1f}\\%) & "
            f"{c['abstain_withhold_incomplete']['served']} "
            f"({100 * c['abstain_withhold_incomplete']['coverage']:.1f}\\%) & "
            f"{c['abstain_withhold_incomplete_and_citations']['served']} "
            f"({100 * c['abstain_withhold_incomplete_and_citations']['coverage']:.1f}\\%) & "
            f"{c['repair']['served']} ({100 * c['repair']['coverage']:.1f}\\%) \\\\")
    lines += [r'\bottomrule', r'\end{tabular}']
    Path(path).write_text('\n'.join(lines) + '\n')


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    e = sub.add_parser('evaluate')
    e.add_argument('--out', type=Path, default=HERE / 'results/gate-modes')
    e.add_argument('--tex', type=Path, default=None)
    e.add_argument('--corpus-tex', type=Path, default=None)
    e.add_argument('--results', type=Path, default=HERE / 'results')
    e.add_argument('--paper', type=Path, default=PAPER)
    a = ap.parse_args()
    res = evaluate(a.results, a.paper)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / 'summary.json').write_text(json.dumps(res, indent=2) + '\n')
    written = []
    if a.tex:
        written += write_tex(res, a.tex)
    if a.corpus_tex:
        write_corpus_tex(res, a.corpus_tex)
        written.append(a.corpus_tex)
    for k, _ in SET_LABELS:
        s = res['sets'][k]
        print(f"{k}: n={s['n']} TP/FP/FN/TN={s['confusion']} "
              f"flag-only served={s['abstain']['served']} ({100*s['abstain']['coverage']:.1f}%) "
              f"err={s['abstain']['served_misstated']}/{s['abstain']['served']} "
              f"CP={s['abstain']['served_error_rate']['cp95']} "
              f"repair served={s['repair']['served']}/{s['n']} "
              f"clean/blocked={s['repair']['repaired_clean']}/{s['repair']['blocked']}")
    print('corpora:')
    for k, v in res['corpora'].items():
        print(f"  {k}: n={v['n']} flagged={v['flagged']} "
              f"flag-only={v['abstain']['served']} ({100*v['abstain']['coverage']:.1f}%) "
              f"strict={v['abstain_withhold_incomplete']['served']} "
              f"strict+cit={v['abstain_withhold_incomplete_and_citations']['served']} "
              f"repair={v['repair']['served']} ({100*v['repair']['coverage']:.1f}%)")
    print('reader issue rate:', res['repair_quality']['reader_eval']['repaired_has_awkward_or_false_claim'])
    print('consistency residual:', res['repair_quality']['consistency_audit']['all_residual_rate'])
    print('frozen unchanged:', res['frozen']['unchanged'])
    if written:
        print('wrote', ', '.join(str(p) for p in written))


if __name__ == '__main__':
    main()
