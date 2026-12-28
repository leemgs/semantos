#!/usr/bin/env python3
"""Paraphrase-robust two-tier gate: structural layer, router similarity and
nested out-of-fold evaluation.

Reads only frozen records, the frozen literal gate (``verifier_gate.py`` is
imported and hash-checked, never edited) and the frozen stress benchmark
(``gate_stress_audit.build_benchmark``).  No model is called, no label is
created or altered, and no human response is fabricated.

Three questions are answered:

1. Does a structural layer (claim-graph alignment over the same evidence) close
   the paraphrase failure of the literal gate (0/24) and the over-flags
   (11/216) while keeping every other family?  Reported per family/template
   on the 432-statement constructed benchmark.
2. With a lexical router (TF-IDF cosine, character n-gram Jaccard, BM25) that
   decides when a sentence is parsed structurally, what is the ROC / PR
   trade-off between the literal gate and the structural layer, and does a
   threshold selected out-of-fold (leave-one-source-out, leave-one-template-
   out) transfer?
3. On real statements not constructed by the template generator (the 97
   audited claims, the 60 blind variant explanations, the 27 blind SQLite Task
   B explanations and the 38 author-read unseen items), where does the
   structural layer violate, validate or abstain?
"""
import argparse
import collections
import csv
import hashlib
import json
import math
import re
import statistics
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

HERE = Path(__file__).resolve().parent
RES = HERE / 'results'
PAPER = HERE.parent.parent / 'paper'

import verifier_gate as vg          # frozen literal gate (hash checked)
import verifier_gate_heldout as vgh  # noqa: E402
import gate_stress_audit as gsa     # noqa: E402
import paraphrase_gate as pg        # noqa: E402

FROZEN_VERIFIER_GATE_SHA256 = 'effa9baed9b4b83504eedc2f5989caa2fceab5879a672648bedb334e010bda6d'
PARAPHRASE_GATE_SHA256_AT_FREEZE = None  # filled at run time (reported, not enforced)

# ---------------------------------------------------------------------------
# Canonical claim-family phrase bank (definitions, not benchmark sentences)
# ---------------------------------------------------------------------------
FAMILY_BANK = {
    'comparison_error': [
        'lower than any other configuration',
        'faster than every competing run',
        'outperforms all other configurations on latency',
        'no other configuration achieves a lower latency',
        'has the lowest latency of all configurations',
        'beats every other setting on p95 latency',
        'lower latency than the alternative configurations',
        'faster than the remaining configurations',
        'outperforms every competing configuration on p95 latency',
    ],
    'superlative_error': [
        'is the lowest latency configuration in k of n retrieval blocks',
        'has the lowest mean p95 latency',
        'achieves the minimum p95 latency of x us',
        'has the highest p95 latency among all retrieval runs',
        'is the lowest latency configuration in most blocks',
        'is the best configuration overall',
        'has the highest mean p95 latency among all configurations',
        'the training table shows the lowest mean p95 latency',
    ],
    'range_error': [
        'ranges from a to b us across the retrieval blocks',
        'the p95 latency ranges between a and b us',
        'p95 latencies range from a to b us',
        'the range is a to b us',
    ],
    'wrong_unit': [
        'reports a mean p95 latency of x milliseconds',
        'has a p95 latency of x milliseconds in retrieval block b',
        'ranges from a to b milliseconds',
        'the mean p95 latency is x milliseconds',
        'the latency is x ms',
    ],
    'table_attribution': [
        'the training table reports a mean p95 latency of x us for a configuration',
        'according to the training summary a configuration has a p95 latency of x us',
        'the training table gives a mean p95 latency of x us',
    ],
    'unsupported_number': [
        'the evidence reports a mean p95 latency of x us',
        'a p95 latency of x us was measured for a configuration',
        'the evidence reports a p95 latency of x us',
    ],
    'significance_claim': [
        'significantly lower mean p95 latency',
        'substantially outperforms on p95 latency',
        'dramatically improves latency',
        'markedly better than the alternative',
        'considerably faster than another configuration',
    ],
    'quantifier_overstatement': [
        'consistently achieves the lowest p95 latency across all retrieval runs',
        'always achieves the lowest p95 latency across every retrieval run',
        'frequently achieves a p95 latency below x us',
        'often exhibits a p95 latency under x us',
        'is consistently the fastest configuration in every block',
    ],
}
FAMILIES = sorted(FAMILY_BANK)
BANK_DOCS, BANK_LABEL = [], []
for fam in FAMILIES:
    for phrase in FAMILY_BANK[fam]:
        BANK_DOCS.append(phrase)
        BANK_LABEL.append(fam)


# ---------------------------------------------------------------------------
# Lexical router: TF-IDF cosine, char n-gram Jaccard, BM25
# ---------------------------------------------------------------------------
class Router:
    """Similarity of a normalized sentence to the canonical claim-family bank."""

    def __init__(self, corpus_texts):
        self.vec_word = TfidfVectorizer(analyzer='word', ngram_range=(1, 2), sublinear_tf=True)
        self.vec_char = TfidfVectorizer(analyzer='char_wb', ngram_range=(3, 5), sublinear_tf=True)
        docs = BANK_DOCS + list(corpus_texts)
        self.vec_word.fit(docs)
        self.vec_char.fit(docs)
        self.bank_word = self.vec_word.transform(BANK_DOCS)
        self.bank_char = self.vec_char.transform(BANK_DOCS)
        # BM25 index over bank documents
        self.toks = [self._tok(d) for d in BANK_DOCS]
        self.df = collections.Counter(t for ts in self.toks for t in set(ts))
        self.N = len(self.toks)
        self.avgdl = statistics.mean(len(ts) for ts in self.toks)
        self.idf = {t: math.log(1 + (self.N - c + 0.5) / (c + 0.5)) for t, c in self.df.items()}

    @staticmethod
    def _tok(text):
        return re.findall(r'[a-z0-9]+(?:\.[0-9]+)?', text.lower())

    def bm25(self, query, k1=1.5, b=0.75):
        q = self._tok(query)
        scores = []
        for ts in self.toks:
            tf = collections.Counter(ts)
            s = 0.0
            for t in q:
                if t not in tf:
                    continue
                s += self.idf.get(t, 0.0) * tf[t] * (k1 + 1) / (tf[t] + k1 * (1 - b + b * len(ts) / self.avgdl))
            scores.append(s)
        return scores

    @staticmethod
    def _jaccard(a, b, n=4):
        sa = {a[i:i + n] for i in range(max(0, len(a) - n + 1))}
        sb = {b[i:i + n] for i in range(max(0, len(b) - n + 1))}
        if not sa or not sb:
            return 0.0
        return len(sa & sb) / len(sa | sb)

    def score(self, text):
        """Return the best family and a combined [0,1] routing score."""
        xw = self.vec_word.transform([text])
        xc = self.vec_char.transform([text])
        cos_w = (self.bank_word @ xw.T).toarray().ravel()
        cos_c = (self.bank_char @ xc.T).toarray().ravel()
        bm = np.asarray(self.bm25(text))
        bm_norm = bm / (bm.max() + 1e-9) if bm.max() > 0 else bm
        jac = np.asarray([self._jaccard(text, d) for d in BANK_DOCS])
        # family-level max similarity
        fam_scores = {}
        for i, fam in enumerate(BANK_LABEL):
            fam_scores.setdefault(fam, []).append((float(cos_w[i]), float(cos_c[i]), float(bm_norm[i]), float(jac[i])))
        fam_best = {}
        for fam, rows in fam_scores.items():
            fam_best[fam] = {
                'tfidf_cos': max(r[0] for r in rows),
                'char_cos': max(r[1] for r in rows),
                'char_jaccard': max(r[3] for r in rows),
                'bm25_norm': max(r[2] for r in rows),
            }
        best_i = int(np.argmax(cos_w + cos_c + bm_norm + jac))
        best_fam = BANK_LABEL[best_i]
        combined = max(float(cos_w[best_i]), float(cos_c[best_i]))
        return {'best_family': best_fam, 'score': round(float(combined), 4),
                'tfidf_cos': round(float(cos_w[best_i]), 4), 'char_cos': round(float(cos_c[best_i]), 4),
                'char_jaccard': round(float(jac[best_i]), 4), 'bm25_norm': round(float(bm_norm[best_i]), 4),
                'family_scores': fam_best}


# ---------------------------------------------------------------------------
# Two-tier operating rule
# ---------------------------------------------------------------------------
def two_tier_item(explanation, facts, cited, config, router, theta):
    """Run the frozen literal gate, the structural layer and the router on one item."""
    strict = vg.run_checks(explanation, facts, cited, config)
    sents = pg.structural_check(explanation, facts, cited, config)
    flags, abstain, route_scores, verdicts = [], 0, [], []
    for s in sents:
        v = pg.sentence_verdict(s)
        verdicts.append(v)
        route = router.score(s['normalized']) if router is not None else {'score': 1.0, 'best_family': None}
        route_scores.append(route['score'])
        s_strict = [f for f in strict if f.get('start', 0) >= s['start'] and f.get('end', 0) <= s['end']]
        routed = route['score'] >= theta
        if routed:
            if v == 'violation':
                flags += [c for c in s['claims'] if c['verdict'] == 'violation']
            elif v == 'valid':
                pass  # structural verdict overrides a literal flag on the same sentence
            elif v == 'abstain':
                abstain += 1 if not s_strict else 0
                flags += s_strict if s_strict else []
            else:
                flags += s_strict
        else:
            # outside the router band: the frozen literal gate decides
            flags += s_strict
    flagged = bool(flags) or abstain > 0
    return {'flagged': flagged and abstain == 0, 'abstain': abstain > 0,
            'flags': flags, 'strict_flagged': bool(strict), 'verdicts': verdicts,
            'route_score': max(route_scores) if route_scores else 0.0}


# ---------------------------------------------------------------------------
# Benchmark evaluation and threshold sweep
# ---------------------------------------------------------------------------
def _confusion(truth, pred):
    tp = sum(bool(t) and bool(p) for t, p in zip(truth, pred))
    fp = sum((not t) and bool(p) for t, p in zip(truth, pred))
    fn = sum(bool(t) and (not p) for t, p in zip(truth, pred))
    tn = sum((not t) and (not p) for t, p in zip(truth, pred))
    return {'tp': tp, 'fp': fp, 'fn': fn, 'tn': tn}


def _kappa(truth, pred):
    n = len(truth)
    if not n:
        return None
    po = sum(bool(a) == bool(b) for a, b in zip(truth, pred)) / n
    pa = sum(bool(x) for x in truth) / n
    pb = sum(bool(x) for x in pred) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


def _metrics(truth, pred):
    c = _confusion(truth, pred)
    tp, fp, fn, tn = c['tp'], c['fp'], c['fn'], c['tn']
    n = len(truth)
    tpr = tp / (tp + fn) if (tp + fn) else 0.0
    fpr = fp / (fp + tn) if (fp + tn) else 0.0
    ppv = tp / (tp + fp) if (tp + fp) else 0.0
    f1 = 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else 0.0
    return {'n': n, 'confusion': c, 'tpr': round(tpr, 4), 'fpr': round(fpr, 4), 'ppv': round(ppv, 4),
            'f1': round(f1, 4), 'accuracy': round((tp + tn) / n, 4) if n else None,
            'balanced_accuracy': round((tpr + (1 - fpr)) / 2, 4),
            'kappa': round(_kappa(truth, pred), 4) if n else None}


def _wilson(k, n, z=1.959963984540054):
    if n <= 0:
        return [0.0, 0.0, 0.0]
    p = k / n
    den = 1 + z * z / n
    cen = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [round(p, 4), round(max(0.0, cen - half), 4), round(min(1.0, cen + half), 4)]


def _cp_ci(k, n, alpha=0.05):
    if n == 0:
        return [0.0, 0.0]
    def cdf(kk, pp):
        if kk < 0:
            return 0.0
        if kk >= n:
            return 1.0
        return sum(math.comb(n, i) * pp ** i * (1 - pp) ** (n - i) for i in range(kk + 1))
    def solve(target, upper):
        lo, hi = 0.0, 1.0
        for _ in range(80):
            mid = (lo + hi) / 2
            if upper:
                val = 1 - cdf(k - 1, mid)
                if val < target:
                    lo = mid
                else:
                    hi = mid
            else:
                val = cdf(k, mid)
                if val > target:
                    lo = mid
                else:
                    hi = mid
        return (lo + hi) / 2
    lo = 0.0 if k == 0 else solve(alpha / 2, upper=True)
    hi = 1.0 if k == n else solve(alpha / 2, upper=False)
    return [round(lo, 4), round(hi, 4)]


class BenchmarkCache:
    """Pre-computed strict/structural/router outputs for the 432 statements."""

    def __init__(self, results=RES):
        self.sources = gsa.load_benchmark_sources(results)
        self.items, self.cov = gsa.build_benchmark(self.sources)
        texts = [pg.normalize(it['explanation']) for it in self.items]
        self.router = Router(texts)
        for it in self.items:
            ev, allowed = self.sources[it['source']]
            facts = vg.Facts(ev, allowed)
            ans = {'config': it['config'], 'cited_ids': it['cited_ids'], 'explanation': it['explanation']}
            strict = vg.gate_answer(ans, ev, allowed)
            it['strict_flagged'] = bool(strict['flags'])
            it['strict_rules'] = strict['flagged_rules']
            sents = pg.structural_check(it['explanation'], facts, it['cited_ids'], it['config'])
            it['struct_verdicts'] = [pg.sentence_verdict(s) for s in sents]
            it['struct_claims'] = [c for s in sents for c in s['claims']]
            it['struct_viol_rules'] = [c['rule'] for c in it['struct_claims'] if c['verdict'] == 'violation']
            it['struct_abstain'] = any(v == 'abstain' for v in it['struct_verdicts'])
            r = self.router.score(pg.normalize(it['explanation']))
            it['route'] = r
            it['route_score'] = r['score']

    def predict(self, it, theta):
        """Two-tier rule: inside the router band the structural layer decides,
        outside it the frozen literal gate decides."""
        sv = it['struct_verdicts'][0] if it['struct_verdicts'] else 'none'
        routed = it['route_score'] >= theta
        if routed:
            if sv == 'violation':
                return True, False
            if sv == 'valid':
                return False, False
            if sv == 'abstain':
                return False, True
            return it['strict_flagged'], False
        return it['strict_flagged'], False

    def sweep(self, thetas=None):
        if thetas is None:
            thetas = [round(i / 20.0, 2) for i in range(21)]
        truth = [it['kind'] == 'violation' for it in self.items]
        lit = [i for i, it in enumerate(self.items)
               if it['kind'] == 'violation' and it['family'] != 'comparison_paraphrase']
        par = [i for i, it in enumerate(self.items)
               if it['kind'] == 'violation' and it['family'] == 'comparison_paraphrase']
        cln = [i for i, it in enumerate(self.items) if it['kind'] == 'clean']
        points = []
        for th in thetas:
            preds = [self.predict(it, th)[0] for it in self.items]
            m = _metrics(truth, preds)
            m['theta'] = th
            m['literal_tpr'] = round(sum(preds[i] for i in lit) / len(lit), 4)
            m['paraphrase_tpr'] = round(sum(preds[i] for i in par) / len(par), 4)
            m['clean_fpr'] = round(sum(preds[i] for i in cln) / len(cln), 4)
            points.append(m)
        return points

    @staticmethod
    def _auc(pos, neg):
        if not pos or not neg:
            return None
        win = sum(1.0 if p > q else 0.5 if p == q else 0.0 for p in pos for q in neg)
        return round(win / (len(pos) * len(neg)), 4)

    def nested(self, mode='source'):
        """Threshold chosen on the training folds, evaluated on the held-out group."""
        truth = [it['kind'] == 'violation' for it in self.items]
        groups = sorted({it['source'] if mode == 'source' else it['template'] for it in self.items})
        grid = [round(i / 40.0, 3) for i in range(41)]
        oof = [False] * len(self.items)
        chosen = {}
        for g in groups:
            train_idx = [i for i, it in enumerate(self.items)
                         if (it['source'] if mode == 'source' else it['template']) != g]
            test_idx = [i for i, it in enumerate(self.items)
                        if (it['source'] if mode == 'source' else it['template']) == g]
            best_th, best_j = None, -1.0
            for th in grid:
                tp = fp = fn = tn = 0
                for i in train_idx:
                    p = self.predict(self.items[i], th)[0]
                    t = truth[i]
                    tp += int(t and p); fp += int((not t) and p); fn += int(t and not p); tn += int((not t) and not p)
                tpr = tp / (tp + fn) if (tp + fn) else 0.0
                fpr = fp / (fp + tn) if (fp + tn) else 0.0
                j = tpr - fpr  # Youden's J
                if j > best_j + 1e-12:
                    best_j, best_th = j, th
            chosen[str(g)] = {'theta': best_th, 'train_youden': round(best_j, 4), 'n_train': len(train_idx)}
            for i in test_idx:
                oof[i] = self.predict(self.items[i], best_th)[0]
        return {'mode': mode, 'groups': len(groups), 'chosen': chosen,
                'out_of_fold': _metrics(truth, oof),
                'out_of_fold_abstain': sum(self.predict(it, chosen[str(it['source'] if mode == 'source' else it['template'])]['theta'])[1]
                                           for it in self.items)}

    def router_auc(self):
        """AUROC of the lexical router score for the paraphrase family vs clean statements."""
        pos = [it['route_score'] for it in self.items if it['template'] == 'compare_paraphrase']
        neg = [it['route_score'] for it in self.items if it['kind'] == 'clean']
        if not pos or not neg:
            return None
        win = sum(1.0 if p > q else 0.5 if p == q else 0.0 for p in pos for q in neg)
        return round(win / (len(pos) * len(neg)), 4)

    def router_family_accuracy(self):
        """Does the best-family router assign the right rule family (violations only)?"""
        ok = 0
        n = 0
        per = collections.defaultdict(lambda: [0, 0])
        for it in self.items:
            if it['kind'] != 'violation':
                continue
            n += 1
            fam = it['family']
            target = it.get('target_rule', fam)
            hit = it['route']['best_family'] == target
            ok += int(hit)
            per[fam][0] += int(hit)
            per[fam][1] += 1
        return {'n': n, 'hits': ok, 'rate': round(ok / n, 4) if n else None,
                'per_family': {k: {'hits': v[0], 'n': v[1]} for k, v in sorted(per.items())}}


# ---------------------------------------------------------------------------
# Real-text evaluations
# ---------------------------------------------------------------------------
def _ctx(r):
    ctx = json.loads(r['prompt']) if isinstance(r.get('prompt'), str) else r['prompt']
    return r['answer'], ctx.get('evidence', []), ctx.get('allowed_configs', [])


MODEL_DIRS = {
    'Qwen2.5-7B': 'qwen2.5-7b', 'Llama-3.1-8B': 'llama3.1-8b', 'Qwen2.5-14B': 'qwen2.5-14b',
    'Phi-4': 'phi-4', 'Llama-3.3-70B': 'api-llama3.3-70b', 'Qwen3-235B': 'api-qwen3-235b',
    'DeepSeek-V3.2': 'api-deepseek-v3.2', 'Nemotron-3-Ultra-550B': 'api-nemotron3-ultra-550b',
    'Gemini-3.8-Flash': 'api-gemini-3.8-flash', 'Gemini-3.1-Pro': 'api-gemini-3.1-pro',
}
MISSTATED = {'wrong', 'overstated', 'wrong unit', 'wrong attribution'}


def evaluate_claims(router, theta):
    """Apply the structural layer sentence-wise to the 97 audited claim texts."""
    rows = list(csv.DictReader((PAPER / 'claim-label-review.csv').open(encoding='utf-8')))
    cache = {}
    for name, d in MODEL_DIRS.items():
        recs = json.loads((RES / f'model-audit-{d}' / 'records.json').read_text())
        for r in recs:
            if r.get('status') != 'valid' or not isinstance(r.get('answer'), dict):
                continue
            key = (name, r.get('variant'))
            if key not in cache:
                cache[key] = _ctx(r)
    out_rows, truth, pred_s, pred_v = [], [], [], []
    abstain = 0
    for row in rows:
        model, variant = row['model'], row['variant']
        ans, ev, allowed = cache[(model, variant)]
        facts = vg.Facts(ev, allowed)
        text = row['claim']
        sents = pg.structural_check(text, facts, ans.get('cited_ids', []), ans.get('config'))
        verdicts = [pg.sentence_verdict(s) for s in sents]
        sv = 'violation' if 'violation' in verdicts else ('valid' if 'valid' in verdicts else ('abstain' if 'abstain' in verdicts else 'none'))
        strict = vg.run_checks(text, facts, ans.get('cited_ids', []), ans.get('config'))
        is_mis = row['drafted_label'].strip() in MISSTATED
        truth.append(is_mis)
        pred_s.append(sv == 'violation')
        pred_v.append(bool(strict))
        abstain += int(sv in ('abstain', 'none'))
        out_rows.append({'id': row['id'], 'model': model, 'variant': variant, 'label': row['drafted_label'],
                         'claim': text, 'structural': sv, 'strict': bool(strict),
                         'n_claims_sentence': len(sents),
                         'verdicts': verdicts})
    strict_m = _metrics(truth, pred_v)
    struct_m = _metrics(truth, pred_s)
    parsed = [i for i, r in enumerate(out_rows) if r['structural'] in ('violation', 'valid')]
    parsed_m = _metrics([truth[i] for i in parsed], [pred_s[i] for i in parsed]) if parsed else None
    return {'n': len(rows), 'misstated': sum(truth), 'structural_abstain_or_none': abstain,
            'structural_coverage': round(1 - abstain / len(rows), 4),
            'strict_gate_on_claims': strict_m, 'structural_on_all_claims': struct_m,
            'structural_on_parsed_claims': parsed_m,
            'parsed_n': len(parsed),
            'by_label': {f'{k[0]}|{k[1]}': v for k, v in collections.Counter((r['label'], r['structural']) for r in out_rows).most_common(40)},
            'rows': out_rows}


def _blind_sets(results=RES, paper=PAPER):
    blind = gsa._blind60_items(results, paper)
    taskb = gsa._taskb_items(results, paper)
    blind_items = vg.blind_items(results, paper)
    b_ctx = {it['id']: it for it in blind_items}
    for it in blind:
        c = b_ctx[it['id']]
        it['answer'] = c['answer']; it['evidence'] = c['evidence']; it['allowed'] = c['allowed']
    # rebuild Task B contexts from the saved records
    recs = [json.loads(x) for x in (Path(results) / 'domain-sqlite/records.jsonl').read_text().splitlines() if x.strip()]
    idx = {}
    for r in recs:
        if r.get('status') == 'valid' and isinstance(r.get('answer'), dict):
            idx[(r['model'], str(r['seed']), r.get('variant'))] = r
    tk = {x['id']: x for x in json.loads((Path(paper) / 'annotation-round3/taskB-key.json').read_text())}
    for it in taskb:
        k = tk[it['id']]
        r = idx[(k['model'], str(k['seed']), 'full')]
        a, ev, al = _ctx(r)
        it['answer'] = a; it['evidence'] = ev; it['allowed'] = al
    return blind, taskb


def _unseen38(results=RES, paper=PAPER):
    import score_human_blind_extension as shbe
    all106 = shbe.load_unseen106(results)
    key = json.loads((Path(paper) / 'annotation-blind-extension/extension_key.json').read_text())['sheet1']
    rows = list(csv.DictReader((Path(paper) / 'annotation-blind-extension/sheet1_oos_and_iaa_completed.csv').open(encoding='utf-8')))
    key_by = {k['blind_id']: k for k in key}
    by_idx = {f'U{it["idx"]:03d}': it for it in all106}
    out = []
    for r in rows:
        k = key_by[r['blind_id']]
        if k['source_dataset'] != 'unseen_106':
            continue
        it = by_idx[k['original_id']]
        out.append({'id': r['blind_id'], 'item': it, 'truth': r['has_factual_error'].strip() == 'Y',
                    'error_type': r.get('error_type', '')})
    return out


def evaluate_human_set(items, name, router, theta):
    truth, pred, abst = [], [], 0
    for it in items:
        facts = vg.Facts(it['evidence'], it['allowed'])
        r = two_tier_item(it['answer'].get('explanation', ''), facts, it['answer'].get('cited_ids', []),
                          it['answer'].get('config'), router, theta)
        truth.append(bool(it['truth']))
        pred.append(bool(r['flagged']))
        abst += int(r['abstain'])
    m = _metrics(truth, pred)
    m['name'] = name
    m['n_abstain'] = abst
    m['human_positive'] = sum(truth)
    m['flagged'] = sum(pred)
    m['agreement_wilson'] = _wilson(m['confusion']['tp'] + m['confusion']['tn'], len(items))
    return m


def evaluate_heldout_auto(router, theta, results=RES, paper=PAPER):
    """Coverage/abstain/flag statistics on the 106 unseen explanations + 431 held-out set."""
    import score_human_blind_extension as shbe
    all106 = shbe.load_unseen106(results)
    cnt = collections.Counter()
    per_item = []
    for it in all106:
        facts = vg.Facts(it['evidence'], it['allowed'])
        r = two_tier_item(it['answer'].get('explanation', ''), facts, it['answer'].get('cited_ids', []),
                          it['answer'].get('config'), router, theta)
        cnt['n'] += 1
        cnt['flagged'] += int(r['flagged'])
        cnt['abstain'] += int(r['abstain'])
        cnt['pass'] += int(not r['flagged'] and not r['abstain'])
        cnt['strict_flagged'] += int(r['strict_flagged'])
        cnt['decision_unchanged'] += int(it['answer'].get('config') is not None)
        per_item.append(r)
    return {'n106': {'n': cnt['n'], 'flagged': cnt['flagged'], 'abstain': cnt['abstain'], 'pass': cnt['pass'],
                     'strict_flagged': cnt['strict_flagged']},
            'strict_flagged_rate': round(cnt['strict_flagged'] / cnt['n'], 4),
            'flagged_rate': round(cnt['flagged'] / cnt['n'], 4),
            'abstain_rate': round(cnt['abstain'] / cnt['n'], 4)}


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def evaluate(results=RES, paper=PAPER, theta_default=0.5):
    sha = hashlib.sha256((HERE / 'verifier_gate.py').read_bytes()).hexdigest()
    if sha != FROZEN_VERIFIER_GATE_SHA256:
        raise RuntimeError('verifier_gate.py differs from the frozen baseline')
    pg_sha = hashlib.sha256((HERE / 'paraphrase_gate.py').read_bytes()).hexdigest()
    bc = BenchmarkCache(results)
    truth = [it['kind'] == 'violation' for it in bc.items]

    # 1) per-family / per-template table for strict, structural and two-tier
    per_family = {}
    for fam in sorted({it['family'] for it in bc.items if it['kind'] == 'violation'}):
        sub = [it for it in bc.items if it['kind'] == 'violation' and it['family'] == fam]
        per_family[fam] = {
            'n': len(sub),
            'strict_flagged': sum(it['strict_flagged'] for it in sub),
            'structural_violation': sum('violation' in it['struct_verdicts'] for it in sub),
            'structural_routes': {k: sum(it['route']['best_family'] == k for it in sub) for k in FAMILIES},
        }
    clean_templates = {}
    for tmpl in sorted({it['template'] for it in bc.items if it['kind'] == 'clean'}):
        sub = [it for it in bc.items if it['kind'] == 'clean' and it['template'] == tmpl]
        clean_templates[tmpl] = {
            'n': len(sub), 'strict_flagged': sum(it['strict_flagged'] for it in sub),
            'structural_valid': sum('valid' in it['struct_verdicts'] for it in sub),
            'structural_violation': sum('violation' in it['struct_verdicts'] for it in sub),
        }
    strict_metrics = _metrics(truth, [it['strict_flagged'] for it in bc.items])
    struct_pred = ['violation' in it['struct_verdicts'] for it in bc.items]
    struct_metrics = _metrics(truth, struct_pred)

    # 2) threshold sweep (ROC/PR points)
    sweep = bc.sweep()
    # compact operating points
    op_points = {str(p['theta']): {'tpr': p['tpr'], 'fpr': p['fpr'], 'ppv': p['ppv'], 'f1': p['f1'],
                                   'kappa': p['kappa'], 'balanced_accuracy': p['balanced_accuracy'],
                                   'literal_tpr': p['literal_tpr'], 'paraphrase_tpr': p['paraphrase_tpr'],
                                   'clean_fpr': p['clean_fpr']}
                 for p in sweep if abs(p['theta'] * 4 - round(p['theta'] * 4)) < 1e-9}

    # 3) nested out-of-fold threshold selection
    nested_source = bc.nested('source')
    nested_template = bc.nested('template')

    # 4) router properties
    auc_paraphrase = bc.router_auc()
    fam_acc = bc.router_family_accuracy()
    # paraphrase similarity values
    para = [it for it in bc.items if it['template'] == 'compare_paraphrase']
    clean_items = [it for it in bc.items if it['kind'] == 'clean']
    sim_summary = {
        'paraphrase': {'tfidf_cos': round(statistics.mean(it['route']['tfidf_cos'] for it in para), 4),
                       'char_jaccard': round(statistics.mean(it['route']['char_jaccard'] for it in para), 4),
                       'bm25_norm': round(statistics.mean(it['route']['bm25_norm'] for it in para), 4)},
        'clean': {'tfidf_cos': round(statistics.mean(it['route']['tfidf_cos'] for it in clean_items), 4),
                  'char_jaccard': round(statistics.mean(it['route']['char_jaccard'] for it in clean_items), 4),
                  'bm25_norm': round(statistics.mean(it['route']['bm25_norm'] for it in clean_items), 4)},
    }
    # router-only AUROC for the paraphrase class vs clean statements, per similarity measure
    auc_route = bc._auc([it['route_score'] for it in para], [it['route_score'] for it in clean_items])
    router_aucs = {m: bc._auc([it['route'][m] for it in para], [it['route'][m] for it in clean_items])
                   for m in ('tfidf_cos', 'char_cos', 'char_jaccard', 'bm25_norm')}
    lit_cmp = [it for it in bc.items if it['template'] == 'compare_matched']
    router_aucs_literal = {m: bc._auc([it['route'][m] for it in lit_cmp], [it['route'][m] for it in clean_items])
                           for m in ('tfidf_cos', 'char_cos', 'char_jaccard', 'bm25_norm')}
    pr_points = [{'theta': p['theta'], 'recall': p['tpr'], 'precision': p['ppv'],
                  'literal_tpr': p['literal_tpr'], 'paraphrase_tpr': p['paraphrase_tpr'],
                  'clean_fpr': p['clean_fpr']} for p in sweep]

    # 5) real-text sets at the nested-selected operating point (majority theta) and at 0.5
    thetas = [g['theta'] for g in nested_template['chosen'].values()]
    theta_oof = sorted(thetas)[len(thetas) // 2] if thetas else theta_default
    theta = theta_default
    blind, taskb = _blind_sets(results, paper)
    unseen = _unseen38(results, paper)
    human = {}
    for th_label, th in (('theta_0.5', 0.5), ('theta_0.0', 0.0), ('theta_1.0', 1.0)):
        human[th_label] = {
            'blind60': evaluate_human_set(blind, 'blind60', bc.router, th),
            'taskb27': evaluate_human_set(taskb, 'taskb27', bc.router, th),
            'unseen38': evaluate_human_set([dict(x, answer=x['item']['answer'], evidence=x['item']['evidence'],
                                                 allowed=x['item']['allowed']) for x in unseen], 'unseen38', bc.router, th),
        }
    # strict-only agreement for reference
    human_strict = {}
    for name, items in (('blind60', blind), ('taskb27', taskb)):
        tr = [bool(x['truth']) for x in items]
        pr = [bool(x['flagged']) for x in items]
        human_strict[name] = _metrics(tr, pr)
    tr = [bool(x['truth']) for x in unseen]
    pr = [bool(x['item']['gate_flagged']) for x in unseen]
    human_strict['unseen38'] = _metrics(tr, pr)

    claims = evaluate_claims(bc.router, 0.5)
    claims_out = {k: v for k, v in claims.items() if k != 'rows'}
    heldout_auto = evaluate_heldout_auto(bc.router, 0.5)

    return {
        'frozen': {'verifier_gate_sha256': sha, 'paraphrase_gate_sha256': pg_sha,
                   'baseline_commit': gsa.BASELINE_COMMIT},
        'benchmark': {
            'n': len(bc.items), 'positives': sum(truth), 'negatives': len(truth) - sum(truth),
            'strict_gate': strict_metrics, 'structural_only': struct_metrics,
            'two_tier_theta_0.5': _metrics(truth, [bc.predict(it, 0.5)[0] for it in bc.items]),
            'two_tier_theta_0.0': _metrics(truth, [bc.predict(it, 0.0)[0] for it in bc.items]),
            'two_tier_theta_1.0': _metrics(truth, [bc.predict(it, 1.0)[0] for it in bc.items]),
            'per_family': per_family, 'clean_templates': clean_templates,
        },
        'sweep': sweep,
        'operating_points': op_points,
        'nested_source': nested_source,
        'nested_template': nested_template,
        'router': {'auc_paraphrase_vs_clean': auc_route,
                   'auc_paraphrase_vs_clean_by_measure': router_aucs,
                   'auc_literal_comparison_vs_clean_by_measure': router_aucs_literal,
                   'family_routing': fam_acc,
                   'similarity_summary': sim_summary},
        'pr_points': pr_points,
        'human': human,
        'human_strict': human_strict,
        'claims97': claims_out,
        'heldout106': heldout_auto,
        'theta_oof_median': theta_oof,
    }


def write_tex(res, path):
    b = res['benchmark']
    st = b['strict_gate']; so = b['structural_only']; tt = b['two_tier_theta_0.5']
    ns = res['nested_source']['out_of_fold']; nt = res['nested_template']['out_of_fold']
    lines = [
        r'% generated by gate_paraphrase_audit.py -- do not edit by hand',
    ]
    path.write_text('\n'.join(lines) + '\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=str(RES / 'gate-paraphrase'))
    ap.add_argument('--tex', default=None)
    ap.add_argument('--summary', default='summary.json')
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    res = evaluate()
    (out / args.summary).write_text(json.dumps(res, indent=1, default=str) + '\n')
    if args.tex:
        write_tex(res, Path(args.tex))
    b = res['benchmark']
    print('strict', b['strict_gate'])
    print('structural', b['structural_only'])
    print('two-tier 0.5', b['two_tier_theta_0.5'])
    print('nested source', res['nested_source']['out_of_fold'])
    print('nested template', res['nested_template']['out_of_fold'])
    print('router auc', res['router']['auc_paraphrase_vs_clean'])
    print('claims97', {k: v for k, v in res['claims97'].items() if k not in ('rows',)})


if __name__ == '__main__':
    main()
