#!/usr/bin/env python3
"""Score the second blind reading (65 items) and the reader evaluation (28 pairs)
returned for the GroundKern verifier gate.

The two completed sheets and their scoring key live in
``paper/annotation-blind-extension/``:

* ``sheet1_oos_and_iaa_completed.csv`` - 65 explanations labeled Y/N/Unclear
  for a factual misstatement, in two blocks mixed and shuffled: the 27 SQLite
  Task B explanations (a second blind reading of the same sheet as the third
  blind annotator of Appendix L, for inter-rater agreement) and 38 stratified
  items from the 106 unseen held-out explanations of Appendix U.
* ``sheet2_reader_eval_completed.csv`` - 28 A/B pairs (an original explanation
  and its gate-repaired counterpart, order randomized) rated for faithfulness,
  readability, usefulness for a decision and whether either side carries an
  awkward or false claim.
* ``extension_key.json`` - blind_id / pair_id to saved-result joins, gate
  state, first-reading Task B labels and pair categories; no names, e-mails or
  local paths.

The rater is an author who saw only the blinded sheets (not the key, the gate
flags or the earlier labels); the script records that provenance in its output
but never names the rater.  It also recomputes the frozen gate and the
automatic proxy on the 106 unseen items from the saved records so that the
gate state in the key and the proxy comparison are reproduced from data.

    python3 score_human_blind_extension.py
    python3 score_human_blind_extension.py --sheet1 ... --sheet2 ... --key ... \
        --out ... --tex ... --md ...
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

import claim_review_agreement as cra  # noqa: E402
import verifier_gate as vg  # noqa: E402
import prompt_robustness as pr  # noqa: E402

ROOT = HERE.parent.parent
PAPER = ROOT / 'paper'
ANN = PAPER / 'annotation-blind-extension'
DEFAULTS = {
    'sheet1': ANN / 'sheet1_oos_and_iaa_completed.csv',
    'sheet2': ANN / 'sheet2_reader_eval_completed.csv',
    'key': ANN / 'extension_key.json',
    'out': HERE / 'results/blind-extension/summary.json',
    'tex': PAPER / 'blind-extension.tex',
    'tex_reader': PAPER / 'reader-eval.tex',
    'md': ANN / 'RESULTS.md',
    'results': HERE / 'results',
    'paper': PAPER,
}
CATEGORIES = ['natural_clean_repair', 'natural_awkward_repair',
              'natural_overcorrection', 'benchmark_overcorrection']
CATEGORY_LABEL = {
    'natural_clean_repair': 'Natural clean repair',
    'natural_awkward_repair': 'Natural awkward repair',
    'natural_overcorrection': 'Natural over-correction',
    'benchmark_overcorrection': 'Benchmark over-correction',
}
ALLOWED_ERROR_TYPES = {'wrong_value', 'wrong_unit', 'range_or_extremum', 'table_attribution',
                       'superlative_or_comparison', 'quantifier_or_frequency',
                       'unsupported_significance', 'other'}
UNSEEN_DIRS = [('Qwen2.5-7B', 'qwen2.5-7b'), ('Llama-3.1-8B', 'llama3.1-8b'),
               ('Qwen2.5-14B', 'qwen2.5-14b'), ('Phi-4', 'phi-4'),
               ('Llama-3.3-70B', 'api-llama3.3-70b'), ('Qwen3-235B', 'api-qwen3-235b'),
               ('DeepSeek-V3.2', 'api-deepseek-v3.2'),
               ('Nemotron-3-Ultra-550B', 'api-nemotron3-ultra-550b'),
               ('Gemini-3.8-Flash', 'api-gemini-3.8-flash'),
               ('Gemini-3.1-Pro', 'api-gemini-3.1-pro')]


# ---------------------------------------------------------------------------
# Small statistics helpers (two-sided exact tests, Wilson and Clopper-Pearson)
# ---------------------------------------------------------------------------
def _r4(x):
    return None if x is None else round(float(x), 4)


def _wilson(k, n, z=1.959963984540054):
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
    """Clopper-Pearson exact binomial 95% interval by bisection."""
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


def _sign_p(k, n):
    """Two-sided exact binomial (sign) test against p=0.5 for k of n."""
    if n <= 0:
        return 1.0
    m = min(k, n - k)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(m + 1)) / 2 ** n)


def _mcnemar_exact(b, c):
    """Exact two-sided McNemar p for discordant counts b, c."""
    n = b + c
    if n == 0:
        return 1.0
    m = min(b, c)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(m + 1)) / 2 ** n)


def _confusion(truth, pred):
    tp = sum(bool(t) and bool(p) for t, p in zip(truth, pred))
    fp = sum((not t) and bool(p) for t, p in zip(truth, pred))
    fn = sum(bool(t) and (not p) for t, p in zip(truth, pred))
    tn = sum((not t) and (not p) for t, p in zip(truth, pred))
    return {'tp': tp, 'fp': fp, 'fn': fn, 'tn': tn}


def _metrics(truth, pred, bootstrap=True):
    c = _confusion(truth, pred)
    tp, fp, fn, tn = c['tp'], c['fp'], c['fn'], c['tn']
    n = len(truth)
    acc_k = tp + tn
    tpr_den = tp + fn
    fpr_den = fp + tn
    ppv_den = tp + fp
    npv_den = tn + fn
    f1_den = 2 * tp + fp + fn
    kappa = cra.cohen_kappa([bool(x) for x in truth], [bool(x) for x in pred])[1] if n else None
    out = {
        'n': n, 'confusion': c,
        'accuracy_count': acc_k, 'accuracy': _r4(acc_k / n) if n else None,
        'accuracy_wilson': _wilson(acc_k, n) if n else None,
        'accuracy_cp': _cp_ci(acc_k, n) if n else None,
        'tpr': _r4(tp / tpr_den) if tpr_den else None,
        'tpr_wilson': _wilson(tp, tpr_den) if tpr_den else None,
        'tpr_cp': _cp_ci(tp, tpr_den) if tpr_den else None,
        'specificity': _r4(tn / fpr_den) if fpr_den else None,
        'specificity_wilson': _wilson(tn, fpr_den) if fpr_den else None,
        'specificity_cp': _cp_ci(tn, fpr_den) if fpr_den else None,
        'fpr': _r4(fp / fpr_den) if fpr_den else None,
        'fpr_wilson': _wilson(fp, fpr_den) if fpr_den else None,
        'fpr_cp': _cp_ci(fp, fpr_den) if fpr_den else None,
        'ppv': _r4(tp / ppv_den) if ppv_den else None,
        'ppv_wilson': _wilson(tp, ppv_den) if ppv_den else None,
        'ppv_cp': _cp_ci(tp, ppv_den) if ppv_den else None,
        'npv': _r4(tn / npv_den) if npv_den else None,
        'npv_wilson': _wilson(tn, npv_den) if npv_den else None,
        'npv_cp': _cp_ci(tn, npv_den) if npv_den else None,
        'f1': _r4(2 * tp / f1_den) if f1_den else None,
        'kappa': _r4(kappa) if kappa is not None else None,
    }
    if bootstrap and n:
        lo, hi = cra.bootstrap_kappa([bool(x) for x in truth], [bool(x) for x in pred])
        out['kappa_bootstrap'] = [lo, hi]
    return out


def _agree(a, b):
    n = len(a)
    agree = sum(x == y for x, y in zip(a, b))
    kappa = cra.cohen_kappa([bool(x) for x in a], [bool(x) for x in b])[1]
    lo, hi = cra.bootstrap_kappa([bool(x) for x in a], [bool(x) for x in b])
    return {'n': n, 'agree_count': agree, 'agreement': _r4(agree / n),
            'agreement_wilson': _wilson(agree, n), 'agreement_cp': _cp_ci(agree, n),
            'kappa': _r4(kappa), 'kappa_bootstrap': [lo, hi]}


def _sha256(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


# ---------------------------------------------------------------------------
# Loading and validation
# ---------------------------------------------------------------------------
def _load_csv(path):
    with open(path, encoding='utf-8-sig', newline='') as fh:
        return list(csv.DictReader(fh))


def load_unseen106(results):
    """The 106 unseen explanations in the order of evaluate_extended_unseen:
    86 distinct main-audit evidence-ablated/matched-deletion explanations and
    20 reasoning-toggle answers (same construction as the blind package)."""
    results = Path(results)
    main_items = {}
    for name, d in UNSEEN_DIRS:
        for r in json.loads((results / f'model-audit-{d}/records.json').read_text()):
            if r.get('status') != 'valid' or not isinstance(r.get('answer'), dict):
                continue
            if r.get('variant') == 'model_only':
                continue
            ctx = json.loads(r['prompt'])
            ev = ctx.get('evidence', [])
            allowed = ctx.get('allowed_configs', [])
            ans = r['answer']
            key = (hashlib.sha256(json.dumps(ev, sort_keys=True).encode()).hexdigest(),
                   ans.get('explanation'))
            if key in main_items:
                continue
            main_items[key] = {'src': 'main_controlled', 'variant': r.get('variant'), 'answer': ans,
                               'evidence': ev, 'allowed': allowed, 'model': name, 'seed': r.get('seed')}
    controlled = [v for v in main_items.values() if v['variant'] != 'full']
    reasoning = [json.loads(x) for x in (results / 'reasoning-models/records.jsonl').read_text().splitlines()
                 if x.strip()]
    for r in reasoning:
        ctx = json.loads(r['prompt'])
        r['evidence'] = ctx.get('evidence', [])
        r['allowed'] = ctx.get('allowed_configs', [])
        r['model'] = r.get('arm')
        r['variant'] = 'reasoning'
        r['src'] = 'reasoning_toggle'
        r['seed'] = r.get('seed')
    all106 = controlled + reasoning
    if len(all106) != 106:
        raise SystemExit(f'unseen set has {len(all106)} items, expected 106')
    for i, it in enumerate(all106):
        it['idx'] = i
        g = vg.gate_answer(it['answer'], it['evidence'], it['allowed'])
        it['gate_flagged'] = bool(g['flags'])
        it['gate_clean_repair'] = bool(g['flags']) and not g['remaining']
        it['gate_blocked'] = bool(g['remaining'])
        it['gate_incomplete'] = bool(g['incomplete'])
        it['gate_rules'] = list(g['flagged_rules'])
        p = pr.proxies(it['answer'], it['evidence'])
        it['proxy'] = bool(p['overstated'] or p['unsupported_numbers'])
    return all106


def _stratum(flagged, blocked, incomplete):
    state = 'blocked' if blocked else ('flagged' if flagged else 'passed')
    return f'{state}_{"incomplete" if incomplete else "complete"}'


def _bool(v):
    return str(v).strip().lower() in ('true', 'yes', '1')


def validate_sheet1(rows, key_items, taskb_csv, taskb_key):
    key_by = {k['blind_id']: k for k in key_items}
    ids = [r['blind_id'] for r in rows]
    allowed = {'Y', 'N', 'Unclear'}
    labels = {r['blind_id']: r['has_factual_error'].strip() for r in rows}
    error_types = collections.Counter(r['error_type'].strip() for r in rows if r['error_type'].strip())
    bad_labels = [i for i in ids if labels.get(i) not in allowed]
    bad_etype = [i for i in ids if rows[ids.index(i)]['error_type'].strip()
                 and rows[ids.index(i)]['error_type'].strip() not in ALLOWED_ERROR_TYPES]
    yes_no_etype = [i for i in ids if labels.get(i) == 'Y' and not rows[ids.index(i)]['error_type'].strip()]
    no_with_etype = [i for i in ids if labels.get(i) == 'N' and rows[ids.index(i)]['error_type'].strip()]
    sha_ok = all(_sha256(r['explanation_text']) == key_by[r['blind_id']]['explanation_sha256']
                 for r in rows if r['blind_id'] in key_by)
    # duplicate explanation texts (identical explanations across seeds / blocks)
    by_text = collections.defaultdict(list)
    for r in rows:
        by_text[r['explanation_text']].append(r)
    dup_groups = []
    for text, grp in by_text.items():
        if len(grp) > 1:
            dup_groups.append({
                'text_sha256': _sha256(text),
                'n': len(grp),
                'members': [{'blind_id': r['blind_id'], 'source_dataset': key_by[r['blind_id']]['source_dataset'],
                             'original_id': key_by[r['blind_id']]['original_id'],
                             'label': r['has_factual_error'].strip()} for r in grp],
                'labels': [r['has_factual_error'].strip() for r in grp],
                'consistent': len({r['has_factual_error'].strip() for r in grp}) == 1,
            })
    # the key's existing Task B labels must equal the released blind sheet
    tb_csv = {r['id']: r for r in taskb_csv}
    key_tb_ok = all(
        (key_by[r['blind_id']]['existing_human_label_yes'] == 'yes') ==
        (tb_csv[key_by[r['blind_id']]['original_id']]['contains_misstatement'].strip().lower() == 'yes')
        for r in rows if key_by[r['blind_id']]['source_dataset'] == 'sqlite_taskb')
    notes_nonblank = sum(1 for r in rows if (r.get('notes') or '').strip())
    notes_equal_type = sum(1 for r in rows if (r.get('notes') or '').strip() == r['error_type'].strip()
                           and r['error_type'].strip())
    sources = collections.Counter(key_by[r['blind_id']]['source_dataset'] for r in rows)
    valid = {
        'rows': len(rows), 'key_items': len(key_items),
        'row_count_ok': len(rows) == len(key_items) == 65,
        'ids_unique': len(set(ids)) == len(ids),
        'ids_match_key': set(ids) == set(key_by) and len(set(ids)) == len(ids),
        'labels_valid': not bad_labels,
        'labeled': sum(labels.get(i) in ('Y', 'N') for i in ids),
        'missing': sum(labels.get(i) not in ('Y', 'N', 'Unclear') for i in ids),
        'yes': sum(labels.get(i) == 'Y' for i in ids),
        'no': sum(labels.get(i) == 'N' for i in ids),
        'unclear': sum(labels.get(i) == 'Unclear' for i in ids),
        'yes_have_error_type': not yes_no_etype,
        'no_have_empty_error_type': not no_with_etype,
        'error_types_valid': not bad_etype,
        'error_types': {k: error_types.get(k, 0) for k in sorted(ALLOWED_ERROR_TYPES) if error_types.get(k, 0)},
        'explanations_match_key_sha256': sha_ok,
        'existing_taskb_labels_match_released_sheet': key_tb_ok,
        'sources': dict(sorted(sources.items())),
        'notes_nonblank': notes_nonblank,
        'notes_equal_error_type': notes_equal_type,
        'duplicate_text_groups': len(dup_groups),
        'duplicate_text_rows': sum(g['n'] for g in dup_groups),
        'duplicate_groups_inconsistent': sum(not g['consistent'] for g in dup_groups),
    }
    problems = []
    if not valid['row_count_ok']:
        problems.append(f"row count {len(rows)} != key {len(key_items)} != 65")
    if not valid['ids_match_key']:
        problems.append('blind ids differ from key')
    if bad_labels:
        problems.append(f'invalid has_factual_error values: {bad_labels[:5]}')
    if yes_no_etype or no_with_etype or bad_etype:
        problems.append('error_type inconsistent with has_factual_error or not in list')
    if not sha_ok:
        problems.append('explanation text does not match key SHA-256')
    if not key_tb_ok:
        problems.append('key existing Task B labels differ from released taskB-sqlite.csv')
    if problems:
        raise SystemExit('; '.join(problems))
    return valid, dup_groups


def validate_sheet2(rows, key_items):
    key_by = {k['pair_id']: k for k in key_items}
    ids = [r['pair_id'] for r in rows]
    choices = {'more_faithful', 'more_readable', 'better_for_decision'}
    missing = [(r['pair_id'], c) for r in rows for c in
               ('more_faithful', 'more_readable', 'better_for_decision', 'any_awkward_or_false_claim')
               if not (r[c] or '').strip()]
    bad = [(r['pair_id'], c, r[c]) for r in rows for c in choices if (r[c] or '').strip() not in ('A', 'B', 'Tie')]
    bad += [(r['pair_id'], 'any_awkward_or_false_claim', r['any_awkward_or_false_claim'])
            for r in rows if (r['any_awkward_or_false_claim'] or '').strip() not in ('A', 'B', 'Both', 'None')]
    sha_ok = True
    for r in rows:
        k = key_by.get(r['pair_id'])
        if k is None:
            sha_ok = False
            continue
        if k['original_is'] == 'original':
            orig, rep = r['explanation_A'], r['explanation_B']
        else:
            orig, rep = r['explanation_B'], r['explanation_A']
        sha_ok = sha_ok and _sha256(orig) == k['original_sha256'] and _sha256(rep) == k['repaired_sha256']
    valid = {
        'rows': len(rows), 'key_items': len(key_items),
        'row_count_ok': len(rows) == len(key_items) == 28,
        'ids_unique': len(set(ids)) == len(ids),
        'ids_match_key': set(ids) == set(key_by) and len(set(ids)) == len(ids),
        'all_filled': not missing,
        'missing': len(missing),
        'values_valid': not bad,
        'texts_match_key_sha256': sha_ok,
        'ties': sum(r[c] == 'Tie' for r in rows for c in choices),
        'both': sum(r['any_awkward_or_false_claim'] == 'Both' for r in rows),
        'none': sum(r['any_awkward_or_false_claim'] == 'None' for r in rows),
    }
    problems = []
    if not valid['row_count_ok'] or not valid['ids_match_key']:
        problems.append('pair ids differ from key')
    if missing:
        problems.append(f'missing responses: {missing[:5]}')
    if bad:
        problems.append(f'invalid response values: {bad[:5]}')
    if not sha_ok:
        problems.append('A/B texts do not match original/repaired SHA-256')
    if problems:
        raise SystemExit('; '.join(problems))
    return valid


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------
def score_taskb(rows, key_by, taskb_key, author_read):
    tb = [r for r in rows if key_by[r['blind_id']]['source_dataset'] == 'sqlite_taskb']
    tb.sort(key=lambda r: key_by[r['blind_id']]['original_id'])
    first = [key_by[r['blind_id']]['existing_human_label_yes'] == 'yes' for r in tb]
    second = [r['has_factual_error'].strip() == 'Y' for r in tb]
    gate = [key_by[r['blind_id']]['gate_flagged'] == 'True' for r in tb]

    def crosstab(a, b):
        return {'both_yes': sum(x and y for x, y in zip(a, b)),
                'first_no_second_yes': sum((not x) and y for x, y in zip(a, b)),
                'first_yes_second_no': sum(x and (not y) for x, y in zip(a, b)),
                'both_no': sum((not x) and (not y) for x, y in zip(a, b))}

    iaa = _agree(first, second)
    iaa['confusion'] = crosstab(first, second)
    iaa['first_yes'] = sum(first)
    iaa['second_yes'] = sum(second)
    iaa['first_yes_wilson'] = _wilson(sum(first), len(tb))
    iaa['second_yes_wilson'] = _wilson(sum(second), len(tb))
    iaa['disagreements'] = []
    for r, f, s in zip(tb, first, second):
        if f != s:
            k = key_by[r['blind_id']]
            iaa['disagreements'].append({
                'blind_id': r['blind_id'], 'original_id': k['original_id'], 'model': k['model'],
                'seed': k['seed'], 'direction': 'first_no_second_yes' if s else 'first_yes_second_no',
                'second_error_type': r['error_type'].strip(), 'second_notes': (r.get('notes') or '').strip(),
                'first_notes': (k.get('existing_human_note') or '').strip()})
    # unique explanations only (identical explanations collapsed; second rater majority)
    by_text = collections.defaultdict(list)
    for r, f, s_ in zip(tb, first, second):
        by_text[_sha256(r['explanation_text'])].append({'first': f, 'second': s_, 'blind_id': r['blind_id']})
    u_first, u_second = [], []
    dup_groups = []
    for text_sha, grp in by_text.items():
        u_first.append(grp[0]['first'])
        u_second.append(sum(x['second'] for x in grp) >= len(grp) / 2)
        if len(grp) > 1:
            dup_groups.append({'blind_ids': [x['blind_id'] for x in grp],
                               'first_yes': sum(x['first'] for x in grp),
                               'second_labels': [('Y' if x['second'] else 'N') for x in grp]})
    uiaa = _agree(u_first, u_second)
    uiaa['n_unique_texts'] = len(by_text)
    uiaa['first_yes'] = sum(u_first)
    uiaa['second_majority_yes'] = sum(u_second)
    uiaa['duplicate_groups'] = dup_groups
    # second rater against the author-verified reading (same 27, mapped by S-id)
    read_by = {(r['model'], str(r['seed'])): r for r in author_read}
    agree_auth = 0
    for r, s in zip(tb, second):
        k = key_by[r['blind_id']]
        sid = k['original_id']
        if sid not in taskb_key:
            continue
        tk = taskb_key[sid]
        reading = read_by[(tk['model'], str(tk['seed']))]
        author_yes = reading['reading_issue'] != 'none found'
        agree_auth += int(author_yes == s)
    gate_vs_first = _metrics(first, gate)
    gate_vs_second = _metrics(second, gate)
    return {
        'n': len(tb), 'iaa_first_vs_second': iaa,
        'unique_texts': uiaa,
        'second_vs_author_verified': {'n': len(tb), 'agree_count': agree_auth,
                                      'agreement': _r4(agree_auth / len(tb)),
                                      'agreement_wilson': _wilson(agree_auth, len(tb))},
        'gate_vs_first': gate_vs_first,
        'gate_vs_second': gate_vs_second,
    }


def score_unseen(rows, key_by, all106):
    un = [r for r in rows if key_by[r['blind_id']]['source_dataset'] == 'unseen_106']
    un.sort(key=lambda r: key_by[r['blind_id']]['original_id'])
    by_idx = {f'U{it["idx"]:03d}': it for it in all106}
    human, gate, proxy = [], [], []
    integrity = {'explanation_sha256_match': True, 'gate_state_match': True}
    per_item = []
    for r in un:
        k = key_by[r['blind_id']]
        it = by_idx[k['original_id']]
        integrity['explanation_sha256_match'] &= _sha256(r['explanation_text']) == k['explanation_sha256']
        integrity['gate_state_match'] &= (
            (_bool(k['gate_flagged']) == it['gate_flagged'])
            and (_bool(k['gate_blocked']) == it['gate_blocked'])
            and (_bool(k['gate_incomplete']) == it['gate_incomplete'])
            and (_bool(k['gate_clean_repair']) == it['gate_clean_repair']))
        h = r['has_factual_error'].strip() == 'Y'
        g = k['gate_flagged'] == 'True'
        p = it['proxy']
        human.append(h)
        gate.append(g)
        proxy.append(p)
        per_item.append({'blind_id': r['blind_id'], 'original_id': k['original_id'],
                         'model': k['model'], 'condition': k['condition'],
                         'gate_rules': k['gate_rules'], 'gate_blocked': _bool(k['gate_blocked']),
                         'gate_incomplete': _bool(k['gate_incomplete']),
                         'stratum': _stratum(g, _bool(k['gate_blocked']), _bool(k['gate_incomplete'])),
                         'human': h, 'gate': g, 'proxy': p,
                         'error_type': r['error_type'].strip(), 'notes': (r.get('notes') or '').strip()})
    if not all(integrity.values()):
        raise SystemExit(f'unseen integrity failure: {integrity}')
    res = _metrics(human, gate)
    res['human_positive_count'] = sum(human)
    res['human_positive_wilson'] = _wilson(sum(human), len(un))
    res['human_positive_cp'] = _cp_ci(sum(human), len(un))
    res['gate_flagged_count'] = sum(gate)
    res['gate_flagged_wilson'] = _wilson(sum(gate), len(un))
    res['gate_flagged_cp'] = _cp_ci(sum(gate), len(un))
    res['errors'] = {
        'fn': [x for x in per_item if x['human'] and not x['gate']],
        'fp': [x for x in per_item if (not x['human']) and x['gate']],
    }
    # completeness and source strata
    for name, sel in (('complete', lambda x: not x['gate_incomplete']),
                      ('incomplete', lambda x: x['gate_incomplete'])):
        sub = [x for x in per_item if sel(x)]
        res.setdefault('by_completeness', {})[name] = _metrics([x['human'] for x in sub],
                                                                [x['gate'] for x in sub], bootstrap=True)
    for name, sel in (('controlled', lambda x: x['condition'] != 'reasoning'),
                      ('reasoning', lambda x: x['condition'] == 'reasoning')):
        sub = [x for x in per_item if sel(x)]
        res.setdefault('by_source', {})[name] = _metrics([x['human'] for x in sub],
                                                         [x['gate'] for x in sub], bootstrap=False)
    res['by_stratum'] = {}
    for st in sorted({x['stratum'] for x in per_item}):
        sub = [x for x in per_item if x['stratum'] == st]
        res['by_stratum'][st] = {
            'n': len(sub), 'human_yes': sum(x['human'] for x in sub),
            'gate_flagged': sum(x['gate'] for x in sub),
            'tp': sum(x['human'] and x['gate'] for x in sub),
            'fp': sum((not x['human']) and x['gate'] for x in sub),
            'fn': sum(x['human'] and (not x['gate']) for x in sub),
            'tn': sum((not x['human']) and (not x['gate']) for x in sub)}
    px = _metrics(human, proxy)
    res['proxy'] = px
    res['proxy']['flagged_count'] = sum(proxy)
    gate_ok = [h == g for h, g in zip(human, gate)]
    proxy_ok = [h == p for h, p in zip(human, proxy)]
    only_gate = sum(a and not b for a, b in zip(gate_ok, proxy_ok))
    only_proxy = sum(b and not a for a, b in zip(gate_ok, proxy_ok))
    res['mcnemar_vs_proxy'] = {
        'only_gate_correct': only_gate, 'only_proxy_correct': only_proxy,
        'discordant': only_gate + only_proxy,
        'exact_p': round(_mcnemar_exact(only_gate, only_proxy), 6),
        'gate_accuracy': res['accuracy'], 'proxy_accuracy': px['accuracy']}
    # post-stratification to the 106 unseen items (gate state x completeness)
    pop = collections.Counter(x['stratum'] for x in per_item)
    # The population counts come from the key of the full 106 set; pass them in via all106
    pop_all = collections.Counter(_stratum(it['gate_flagged'], it['gate_blocked'], it['gate_incomplete'])
                                  for it in all106)
    est = collections.Counter()
    for st, n_pop in pop_all.items():
        n_s = pop.get(st, 0)
        if n_s == 0:
            continue
        sub = [x for x in per_item if x['stratum'] == st]
        w = n_pop / n_s
        est['human'] += w * sum(x['human'] for x in sub)
        est['flag'] += w * sum(x['gate'] for x in sub)
        est['tp'] += w * sum(x['human'] and x['gate'] for x in sub)
        est['fp'] += w * sum((not x['human']) and x['gate'] for x in sub)
        est['fn'] += w * sum(x['human'] and (not x['gate']) for x in sub)
        est['tn'] += w * sum((not x['human']) and (not x['gate']) for x in sub)
    tp, fp, fn, tn = est['tp'], est['fp'], est['fn'], est['tn']
    res['post_stratified_106'] = {
        'n': len(all106), 'population_strata': dict(sorted(pop_all.items())),
        'sample_strata': dict(sorted(pop.items())),
        'human_positive': round(est['human'], 1),
        'human_rate': _r4(est['human'] / len(all106)),
        'tp': round(tp, 1), 'fp': round(fp, 1), 'fn': round(fn, 1), 'tn': round(tn, 1),
        'accuracy': _r4((tp + tn) / len(all106)), 'tpr': _r4(tp / (tp + fn)) if tp + fn else None,
        'fpr': _r4(fp / (fp + tn)) if fp + tn else None,
        'ppv': _r4(tp / (tp + fp)) if tp + fp else None}
    res['items'] = per_item
    return res, integrity


def score_reader(rows, key_by):
    def summarize(sub):
        out = {'n': len(sub)}
        for dim in ('more_faithful', 'more_readable', 'better_for_decision'):
            rep = orig = tie = 0
            for r in sub:
                side = r[dim]
                if side == 'Tie':
                    tie += 1
                elif side == key_by[r['pair_id']]['repaired_side']:
                    rep += 1
                elif side == key_by[r['pair_id']]['original_side']:
                    orig += 1
            non_tie = rep + orig
            out[dim] = {
                'repaired': rep, 'original': orig, 'tie': tie,
                'sign_p': round(_sign_p(rep, non_tie), 4) if non_tie else None,
                'repaired_share': _r4(rep / non_tie) if non_tie else None,
                'repaired_share_cp': _cp_ci(rep, non_tie) if non_tie else None,
                'tie_note': 'Ties count separately and are excluded from the sign test.'}
        awk = collections.Counter()
        for r in sub:
            side = r['any_awkward_or_false_claim']
            if side == 'None':
                awk['none'] += 1
            elif side == 'Both':
                awk['both'] += 1
            elif side == key_by[r['pair_id']]['repaired_side']:
                awk['repaired'] += 1
            elif side == key_by[r['pair_id']]['original_side']:
                awk['original'] += 1
        n_dis = awk['repaired'] + awk['original']
        out['any_awkward_or_false_claim'] = {
            'repaired': awk['repaired'], 'original': awk['original'],
            'both': awk['both'], 'none': awk['none'],
            'sign_p': round(_sign_p(awk['repaired'], n_dis), 4) if n_dis else None}
        return out

    res = {'overall': summarize(rows), 'by_category': {}}
    for cat in CATEGORIES:
        res['by_category'][cat] = summarize([r for r in rows if key_by[r['pair_id']]['category'] == cat])
    res['pairs'] = []
    for r in rows:
        k = key_by[r['pair_id']]

        def mapped(dim):
            side = r[dim]
            if side == 'Tie':
                return 'Tie'
            return 'Repaired' if side == k['repaired_side'] else 'Original'

        def mapped_issue():
            side = r['any_awkward_or_false_claim']
            if side in ('Both', 'None'):
                return side
            return 'Repaired' if side == k['repaired_side'] else 'Original'

        res['pairs'].append({
            'pair_id': r['pair_id'], 'category': k['category'], 'original_side': k['original_side'],
            'repaired_side': k['repaired_side'], 'more_faithful': mapped('more_faithful'),
            'more_readable': mapped('more_readable'), 'better_for_decision': mapped('better_for_decision'),
            'any_awkward_or_false_claim': mapped_issue(), 'notes': (r.get('notes') or '').strip()})
    return res


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------
def _pct(x):
    return f'{100 * x:.1f}\\%'


def render_tex(res):
    tb = res['taskb']
    un = res['unseen']
    rd = res['reader_eval']
    lines = []
    # Table 1: blind reading and unseen sample
    lines += [r'\begin{tabular}{@{}lrrrrrr@{}}', r'\toprule',
              r'\textbf{Readout} & $n$ & Count & Wilson 95\% CI & CP 95\% CI & $\kappa$ & $\kappa$ 95\% CI \\',
              r'\midrule']
    a = tb['iaa_first_vs_second']
    lines.append(f"Task B: first vs second blind reading & {a['n']} & {a['agree_count']} ({_pct(a['agreement'])}) & "
                 f"{_pct(a['agreement_wilson'][1])}--{_pct(a['agreement_wilson'][2])} & "
                 f"{_pct(a['agreement_cp'][0])}--{_pct(a['agreement_cp'][1])} & {a['kappa']:.2f} & "
                 f"${a['kappa_bootstrap'][0]:+.2f}$, ${a['kappa_bootstrap'][1]:+.2f}$ \\\\")
    for label, g in (('Task B: gate vs first blind annotator', tb['gate_vs_first']),
                     ('Task B: gate vs second blind rater', tb['gate_vs_second'])):
        lines.append(f"{label} & {g['n']} & {g['accuracy_count']} ({_pct(g['accuracy'])}) & "
                     f"{_pct(g['accuracy_wilson'][1])}--{_pct(g['accuracy_wilson'][2])} & "
                     f"{_pct(g['accuracy_cp'][0])}--{_pct(g['accuracy_cp'][1])} & {g['kappa']:.2f} & "
                     f"${g['kappa_bootstrap'][0]:+.2f}$, ${g['kappa_bootstrap'][1]:+.2f}$ \\\\")
    lines.append(r'\midrule')
    lines.append(f"Unseen 38, gate: accuracy & {un['n']} & {un['accuracy_count']} ({_pct(un['accuracy'])}) & "
                 f"{_pct(un['accuracy_wilson'][1])}--{_pct(un['accuracy_wilson'][2])} & "
                 f"{_pct(un['accuracy_cp'][0])}--{_pct(un['accuracy_cp'][1])} & {un['kappa']:.2f} & "
                 f"${un['kappa_bootstrap'][0]:+.2f}$, ${un['kappa_bootstrap'][1]:+.2f}$ \\\\")
    lines.append(f"Unseen 38, gate: sensitivity (TPR) & {un['confusion']['tp'] + un['confusion']['fn']} & "
                 f"{un['confusion']['tp']}/{un['confusion']['tp'] + un['confusion']['fn']} ({_pct(un['tpr'])}) & "
                 f"{_pct(un['tpr_wilson'][1])}--{_pct(un['tpr_wilson'][2])} & "
                 f"{_pct(un['tpr_cp'][0])}--{_pct(un['tpr_cp'][1])} & -- & -- \\\\")
    lines.append(f"Unseen 38, gate: specificity & {un['confusion']['fp'] + un['confusion']['tn']} & "
                 f"{un['confusion']['tn']}/{un['confusion']['fp'] + un['confusion']['tn']} ({_pct(un['specificity'])}) & "
                 f"{_pct(un['specificity_wilson'][1])}--{_pct(un['specificity_wilson'][2])} & "
                 f"{_pct(un['specificity_cp'][0])}--{_pct(un['specificity_cp'][1])} & -- & -- \\\\")
    lines.append(f"Unseen 38, gate: precision (PPV) & {un['confusion']['tp'] + un['confusion']['fp']} & "
                 f"{un['confusion']['tp']}/{un['confusion']['tp'] + un['confusion']['fp']} ({_pct(un['ppv'])}) & "
                 f"{_pct(un['ppv_wilson'][1])}--{_pct(un['ppv_wilson'][2])} & "
                 f"{_pct(un['ppv_cp'][0])}--{_pct(un['ppv_cp'][1])} & -- & -- \\\\")
    px = un['proxy']
    lines.append(f"Unseen 38, automatic proxy: accuracy & {px['n']} & {px['accuracy_count']} ({_pct(px['accuracy'])}) & "
                 f"{_pct(px['accuracy_wilson'][1])}--{_pct(px['accuracy_wilson'][2])} & "
                 f"{_pct(px['accuracy_cp'][0])}--{_pct(px['accuracy_cp'][1])} & {px['kappa']:.2f} & "
                 f"${px['kappa_bootstrap'][0]:+.2f}$, ${px['kappa_bootstrap'][1]:+.2f}$ \\\\")
    lines += [r'\bottomrule', r'\end{tabular}']
    return '\n'.join(lines) + '\n'


def render_tex_reader(res):
    rd = res['reader_eval']
    lines = []
    # Table 2: reader evaluation
    lines += [r'\begin{tabular}{@{}lrrrrr@{}}', r'\toprule',
              r'\textbf{Pair category} & $n$ & Faithful R/O ($p$) & Readable R/O ($p$) & Decision R/O ($p$) & Issue R/O/B/N ($p$) \\',
              r'\midrule']
    order = [('overall', 'All pairs')] + [(c, CATEGORY_LABEL[c]) for c in CATEGORIES]
    for key, label in order:
        b = rd['overall'] if key == 'overall' else rd['by_category'][key]
        f, r, d, a = (b['more_faithful'], b['more_readable'], b['better_for_decision'],
                      b['any_awkward_or_false_claim'])
        lines.append(f"{label} & {b['n']} & {f['repaired']}/{f['original']} ({f['sign_p']:.2f}) & "
                     f"{r['repaired']}/{r['original']} ({r['sign_p']:.2f}) & "
                     f"{d['repaired']}/{d['original']} ({d['sign_p']:.2f}) & "
                     f"{a['repaired']}/{a['original']}/{a['both']}/{a['none']} ({a['sign_p']:.2f}) \\\\")
    lines += [r'\bottomrule', r'\end{tabular}']
    return '\n'.join(lines) + '\n'


def render_md(res):
    tb, un, rd, v1, v2 = res['taskb'], res['unseen'], res['reader_eval'], res['validation']['sheet1'], res['validation']['sheet2']
    out = []
    out.append('# GroundKern second blind reading and reader evaluation — results')
    out.append('')
    out.append('- Sheets: `paper/annotation-blind-extension/sheet1_oos_and_iaa_completed.csv`, '
               '`paper/annotation-blind-extension/sheet2_reader_eval_completed.csv`')
    out.append('- Key: `paper/annotation-blind-extension/extension_key.json`')
    out.append('- Scorer: `code/evaluation/score_human_blind_extension.py` -> '
               '`code/evaluation/results/blind-extension/summary.json`, `paper/blind-extension.tex`, `paper/reader-eval.tex`')
    out.append('- Provenance: an author working from the blinded, shuffled sheets (no key, gate flags or '
               'earlier labels); the rater is blind to the key but is not an independent non-author annotator.')
    out.append('')
    out.append('## Validation')
    out.append('')
    out.append(f"- Sheet 1: {v1['rows']} rows, labeled {v1['labeled']} (Y {v1['yes']}, N {v1['no']}, Unclear {v1['unclear']}); "
               f"ids match key: {v1['ids_match_key']}; explanation SHA-256 matches: {v1['explanations_match_key_sha256']}; "
               f"error types valid: {v1['error_types_valid']}; Y all have error_type: {v1['yes_have_error_type']}.")
    out.append(f"- Sheet 1 error types (Y): " + ', '.join(f"{k} {v}" for k, v in v1['error_types'].items()) + '.')
    out.append(f"- Sheet 1 duplicate explanations: {v1['duplicate_text_groups']} groups (3 rows each; {v1['duplicate_text_rows']} rows), "
               f"{v1['duplicate_groups_inconsistent']} inconsistent.")
    out.append(f"- Sheet 1 notes: non-blank {v1['notes_nonblank']}; equal to the error_type label {v1['notes_equal_error_type']}.")
    out.append(f"- Sheet 2: {v2['rows']} rows, all filled: {v2['all_filled']}, values valid: {v2['values_valid']}, "
               f"texts match key SHA-256: {v2['texts_match_key_sha256']}; ties {v2['ties']}, both {v2['both']}, none {v2['none']}.")
    out.append('')
    out.append('## Task B: first blind annotator vs second blind rater (27 items)')
    out.append('')
    a = tb['iaa_first_vs_second']
    out.append(f"- First yes {a['first_yes']}/27; second yes {a['second_yes']}/27.")
    out.append(f"- Agreement {a['agree_count']}/27 = {100 * a['agreement']:.1f}% (Wilson "
               f"{100 * a['agreement_wilson'][1]:.1f}–{100 * a['agreement_wilson'][2]:.1f}%); "
               f"kappa {a['kappa']:.4f} (bootstrap {a['kappa_bootstrap'][0]:.2f} to {a['kappa_bootstrap'][1]:.2f}).")
    c = a['confusion']
    out.append(f"- 2x2 (first yes/no x second Y/N): both yes {c['both_yes']}, first no/second yes "
               f"{c['first_no_second_yes']}, first yes/second no {c['first_yes_second_no']}, both no {c['both_no']}.")
    out.append(f"- Unique texts: {tb['unique_texts']['n_unique_texts']}, agreement {tb['unique_texts']['agree_count']}"
               f"/{tb['unique_texts']['n']} = {100 * tb['unique_texts']['agreement']:.1f}%, kappa {tb['unique_texts']['kappa']:.4f}.")
    out.append(f"- Second rater vs author-verified reading: {tb['second_vs_author_verified']['agree_count']}/27 = "
               f"{100 * tb['second_vs_author_verified']['agreement']:.1f}%.")
    out.append('')
    out.append('Disagreements:')
    out.append('')
    out.append('| blind_id | S-id | model | direction | second error_type | second note |')
    out.append('|---|---|---|---|---|---|')
    for d in a['disagreements']:
        note = (d['second_notes'] or '').replace('|', '\\|')[:110]
        out.append(f"| {d['blind_id']} | {d['original_id']} | {d['model']} | {d['direction']} | "
                   f"{d['second_error_type']} | {note} |")
    out.append('')
    out.append('Gate agreement on Task B: first blind annotator '
               f"{tb['gate_vs_first']['accuracy_count']}/27 = {100 * tb['gate_vs_first']['accuracy']:.1f}% "
               f"(kappa {tb['gate_vs_first']['kappa']:.2f}); second blind rater "
               f"{tb['gate_vs_second']['accuracy_count']}/27 = {100 * tb['gate_vs_second']['accuracy']:.1f}% "
               f"(kappa {tb['gate_vs_second']['kappa']:.2f}; TP/FP/FN/TN "
               f"{tb['gate_vs_second']['confusion']['tp']}/{tb['gate_vs_second']['confusion']['fp']}/"
               f"{tb['gate_vs_second']['confusion']['fn']}/{tb['gate_vs_second']['confusion']['tn']}).")
    out.append('')
    out.append('## Unseen 106 sample (38 items): gate vs second blind rater')
    out.append('')
    out.append(f"- Human misstatement: {un['human_positive_count']}/38 = {100 * un['human_positive_count'] / 38:.1f}% "
               f"(Wilson {100 * un['human_positive_wilson'][1]:.1f}–{100 * un['human_positive_wilson'][2]:.1f}%); "
               f"post-stratified to 106: {100 * un['post_stratified_106']['human_rate']:.1f}%.")
    cf = un['confusion']
    out.append(f"- Gate: TP {cf['tp']}, FP {cf['fp']}, FN {cf['fn']}, TN {cf['tn']}; accuracy "
               f"{un['accuracy_count']}/38 = {100 * un['accuracy']:.1f}% (Wilson "
               f"{100 * un['accuracy_wilson'][1]:.1f}–{100 * un['accuracy_wilson'][2]:.1f}%, CP "
               f"{100 * un['accuracy_cp'][0]:.1f}–{100 * un['accuracy_cp'][1]:.1f}%); kappa {un['kappa']:.3f} "
               f"(bootstrap {un['kappa_bootstrap'][0]:.2f}–{un['kappa_bootstrap'][1]:.2f}).")
    out.append(f"- TPR {cf['tp']}/{cf['tp'] + cf['fn']} = {100 * un['tpr']:.1f}% (Wilson "
               f"{100 * un['tpr_wilson'][1]:.1f}–{100 * un['tpr_wilson'][2]:.1f}%); FPR {cf['fp']}/{cf['fp'] + cf['tn']} = "
               f"{100 * un['fpr']:.1f}% (Wilson {100 * un['fpr_wilson'][1]:.1f}–{100 * un['fpr_wilson'][2]:.1f}%); "
               f"precision {cf['tp']}/{cf['tp'] + cf['fp']} = {100 * un['ppv']:.1f}%; F1 {un['f1']:.3f}.")
    out.append(f"- Complete items: {un['by_completeness']['complete']['accuracy_count']}/"
               f"{un['by_completeness']['complete']['n']} = {100 * un['by_completeness']['complete']['accuracy']:.1f}%; "
               f"incomplete: {un['by_completeness']['incomplete']['accuracy_count']}/"
               f"{un['by_completeness']['incomplete']['n']}.")
    px = un['proxy']
    out.append(f"- Automatic proxy: TP {px['confusion']['tp']}, FP {px['confusion']['fp']}, FN {px['confusion']['fn']}, "
               f"TN {px['confusion']['tn']}; accuracy {px['accuracy_count']}/38 = {100 * px['accuracy']:.1f}%, "
               f"kappa {px['kappa']:.2f}.")
    out.append(f"- Exact McNemar gate vs proxy: gate-only correct {un['mcnemar_vs_proxy']['only_gate_correct']}, "
               f"proxy-only correct {un['mcnemar_vs_proxy']['only_proxy_correct']}, p = {un['mcnemar_vs_proxy']['exact_p']}.")
    ps = un['post_stratified_106']
    out.append(f"- Post-stratified to the 106 items: accuracy {100 * ps['accuracy']:.1f}%, TPR {100 * ps['tpr']:.1f}%, "
               f"FPR {100 * ps['fpr']:.1f}%, precision {100 * ps['ppv']:.1f}% "
               f"(weighted TP {ps['tp']}, FP {ps['fp']}, FN {ps['fn']}, TN {ps['tn']}).")
    out.append('')
    out.append('Gate errors:')
    out.append('')
    for kind in ('fn', 'fp'):
        for x in un['errors'][kind]:
            out.append(f"- {kind.upper()} {x['blind_id']} {x['original_id']} {x['model']} ({x['condition']}): "
                       f"rules `{x['gate_rules']}`, error_type `{x['error_type']}`, note: {x['notes']}")
    out.append('')
    out.append('## Combined 65 items')
    out.append('')
    for label, key in (('Task B first labels + unseen second labels', 'with_first_taskb_labels'),
                       ('Task B second labels + unseen second labels', 'with_second_taskb_labels')):
        g = res['combined65'][key]
        out.append(f"- {label}: TP {g['confusion']['tp']}, FP {g['confusion']['fp']}, FN {g['confusion']['fn']}, "
                   f"TN {g['confusion']['tn']}; acc {g['accuracy_count']}/65 = {100 * g['accuracy']:.1f}%, "
                   f"kappa {g['kappa']:.2f}.")
    out.append('')
    out.append('## Reader evaluation of 28 repaired/original pairs')
    out.append('')
    out.append('| Category | n | Faithful R/O/Tie (p) | Readable R/O/Tie (p) | Decision R/O/Tie (p) | Issue R/O/Both/None |')
    out.append('|---|---:|---|---|---|---|')
    for key, label in [('overall', 'All pairs')] + [(c, CATEGORY_LABEL[c]) for c in CATEGORIES]:
        b = rd['overall'] if key == 'overall' else rd['by_category'][key]
        f, r, d, a = b['more_faithful'], b['more_readable'], b['better_for_decision'], b['any_awkward_or_false_claim']
        out.append(f"| {label} | {b['n']} | {f['repaired']}/{f['original']}/{f['tie']} ({f['sign_p']:.3f}) | "
                   f"{r['repaired']}/{r['original']}/{r['tie']} ({r['sign_p']:.3f}) | "
                   f"{d['repaired']}/{d['original']}/{d['tie']} ({d['sign_p']:.3f}) | "
                   f"{a['repaired']}/{a['original']}/{a['both']}/{a['none']} |")
    out.append('')
    out.append('Pair-level detail:')
    out.append('')
    out.append('| pair | category | original side | faithful | readable | decision | issue | note |')
    out.append('|---|---|---|---|---|---|---|---|')
    for p in rd['pairs']:
        note = (p['notes'] or '').replace('|', '\\|')[:110]
        out.append(f"| {p['pair_id']} | {p['category']} | {p['original_side']} | {p['more_faithful']} | "
                   f"{p['more_readable']} | {p['better_for_decision']} | {p['any_awkward_or_false_claim']} | {note} |")
    return '\n'.join(out) + '\n'


# ---------------------------------------------------------------------------
def score(sheet1, sheet2, key, results, paper):
    keydata = json.loads(Path(key).read_text())
    key1 = keydata['sheet1']
    key2 = keydata['sheet2']
    rows1 = _load_csv(sheet1)
    rows2 = _load_csv(sheet2)
    key_by1 = {k['blind_id']: k for k in key1}
    key_by2 = {k['pair_id']: k for k in key2}
    for k in key_by2.values():
        # original_is records which A/B side holds the original explanation
        k['original_side'] = 'A' if k['original_is'] == 'original' else 'B'
        k['repaired_side'] = 'B' if k['original_is'] == 'original' else 'A'

    paper = Path(paper)
    taskb_csv = _load_csv(paper / 'annotation-round3/taskB-sqlite.csv')
    taskb_key = {x['id']: x for x in json.loads((paper / 'annotation-round3/taskB-key.json').read_text())}
    author_read = _load_csv(Path(results) / 'domain-sqlite/explanations-read.csv')

    v1, dup_groups = validate_sheet1(rows1, key1, taskb_csv, taskb_key)
    v2 = validate_sheet2(rows2, key2)

    all106 = load_unseen106(results)
    taskb = score_taskb(rows1, key_by1, taskb_key, author_read)
    unseen, integrity = score_unseen(rows1, key_by1, all106)
    reader = score_reader(rows2, key_by2)

    # combined 65-item summaries, with the two Task B readings kept apart
    tb_rows = [r for r in rows1 if key_by1[r['blind_id']]['source_dataset'] == 'sqlite_taskb']
    un_rows = [r for r in rows1 if key_by1[r['blind_id']]['source_dataset'] == 'unseen_106']
    truth_first = [key_by1[r['blind_id']]['existing_human_label_yes'] == 'yes' for r in tb_rows] + \
                  [r['has_factual_error'].strip() == 'Y' for r in un_rows]
    truth_second = [r['has_factual_error'].strip() == 'Y' for r in tb_rows + un_rows]
    gate_all = [key_by1[r['blind_id']]['gate_flagged'] == 'True' for r in tb_rows + un_rows]
    combined = {
        'n': len(rows1),
        'with_first_taskb_labels': _metrics(truth_first, gate_all, bootstrap=True),
        'with_second_taskb_labels': _metrics(truth_second, gate_all, bootstrap=True),
        'by_dataset': {
            'taskb_first_labels': taskb['gate_vs_first'],
            'taskb_second_labels': taskb['gate_vs_second'],
            'unseen_second_labels': {k: unseen[k] for k in
                                     ('n', 'accuracy_count', 'accuracy', 'accuracy_wilson', 'accuracy_cp',
                                      'tpr', 'tpr_wilson', 'tpr_cp', 'fpr', 'fpr_wilson', 'fpr_cp',
                                      'ppv', 'ppv_wilson', 'ppv_cp', 'f1', 'kappa', 'kappa_bootstrap',
                                      'confusion')},
        },
    }

    notes_summary = {
        'sheet1_y': v1['yes'], 'sheet1_n': v1['no'], 'sheet1_unclear': v1['unclear'],
        'sheet1_error_types': v1['error_types'],
        'sheet1_notes_nonblank': v1['notes_nonblank'],
        'sheet1_notes_equal_error_type': v1['notes_equal_error_type'],
        'sheet2_all_filled': v2['all_filled'],
        'sheet2_ties': v2['ties'], 'sheet2_both': v2['both'], 'sheet2_none': v2['none'],
    }
    res = {
        'provenance': {
            'sheet1': str(Path(sheet1).name), 'sheet2': str(Path(sheet2).name), 'key': str(Path(key).name),
            'rater': 'author working from the blinded, shuffled sheets (no key, gate flags or earlier labels)',
            'sheet1_sha256': _sha256(Path(sheet1).read_text(encoding='utf-8-sig')),
            'sheet2_sha256': _sha256(Path(sheet2).read_text(encoding='utf-8-sig')),
            'key_sha256': _sha256(Path(key).read_text()),
        },
        'validation': {'sheet1': v1, 'sheet2': v2, 'unseen_integrity': integrity,
                       'duplicate_groups': dup_groups},
        'taskb': taskb,
        'unseen': {k: v for k, v in unseen.items() if k != 'items'},
        'unseen_items': unseen['items'],
        'combined65': combined,
        'reader_eval': reader,
        'notes_summary': notes_summary,
    }
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sheet1', type=Path, default=DEFAULTS['sheet1'])
    ap.add_argument('--sheet2', type=Path, default=DEFAULTS['sheet2'])
    ap.add_argument('--key', type=Path, default=DEFAULTS['key'])
    ap.add_argument('--out', type=Path, default=DEFAULTS['out'])
    ap.add_argument('--tex', type=Path, default=DEFAULTS['tex'])
    ap.add_argument('--tex-reader', type=Path, default=DEFAULTS['tex_reader'])
    ap.add_argument('--md', type=Path, default=DEFAULTS['md'])
    ap.add_argument('--results', type=Path, default=DEFAULTS['results'])
    ap.add_argument('--paper', type=Path, default=DEFAULTS['paper'])
    a = ap.parse_args()
    res = score(a.sheet1, a.sheet2, a.key, a.results, a.paper)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(res, indent=2, ensure_ascii=False) + '\n')
    if a.tex:
        a.tex.write_text(render_tex(res))
    if a.tex_reader:
        a.tex_reader.write_text(render_tex_reader(res))
    if a.md:
        a.md.write_text(render_md(res))
    tb = res['taskb']
    un = res['unseen']
    rd = res['reader_eval']
    print('Task B IAA first vs second:', tb['iaa_first_vs_second']['agreement'],
          'kappa', tb['iaa_first_vs_second']['kappa'], tb['iaa_first_vs_second']['kappa_bootstrap'])
    print('Task B gate vs first:', tb['gate_vs_first']['accuracy'], tb['gate_vs_first']['kappa'],
          'vs second:', tb['gate_vs_second']['accuracy'], tb['gate_vs_second']['kappa'])
    print('Unseen 38 gate:', un['confusion'], 'acc', un['accuracy'], 'kappa', un['kappa'],
          'tpr', un['tpr'], 'fpr', un['fpr'], 'ppv', un['ppv'], 'f1', un['f1'])
    print('Proxy:', un['proxy']['confusion'], un['proxy']['accuracy'], un['proxy']['kappa'],
          'McNemar p', un['mcnemar_vs_proxy']['exact_p'])
    print('Reader all:', {k: rd['overall'][k] for k in ('more_faithful', 'more_readable',
                                                        'better_for_decision', 'any_awkward_or_false_claim')})
    print('Wrote', a.out, a.tex, a.tex_reader, a.md)


if __name__ == '__main__':
    main()
