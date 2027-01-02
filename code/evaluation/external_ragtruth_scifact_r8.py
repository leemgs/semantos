#!/usr/bin/env python3
"""R8 external out-of-distribution validation on two public human-annotated
corpora: RAGTruth (ParticleMedia, MIT) and SciFact (AllenAI, CC BY-NC 2.0).

The paper's instruments were developed on one single-host kernel task.  This
script transports the *frozen* deterministic instruments to real, public,
human-annotated external corpora and reports where they generalise and where
they degrade.  No new label, model call or observation is created: the only
new data are the two public corpora, downloaded once from pinned URLs, hashed
(SHA-256) and reduced to compact per-item derived feature tables that are
committed with the paper (raw corpus text is not redistributed).

Data provenance (pinned; verified in this environment)
------------------------------------------------------
* RAGTruth, GitHub ``ParticleMedia/RAGTruth`` commit
  ``c103204b9ce28d6bbad859304bf30de72b8ed8fe`` (MIT License):
  ``dataset/response.jsonl``  17,790 rows, SHA-256 e4c2e4ac...e18073
  ``dataset/source_info.jsonl`` 2,965 rows, SHA-256 0dffc26e...d578b
  Paper: Niu et al., ACL 2024 (2024.acl-long.585).
* SciFact, official release tarball
  https://scifact.s3-us-west-2.amazonaws.com/release/latest/data.tar.gz
  SHA-256 11c621288d41ac144d29b13b0f8503b3820b7d6e8b1f6ff24dff335c196d76be
  (checksum published in the allenai/scifact HF dataset: dataset_infos.json),
  CC BY-NC 2.0.  Files: claims_train.jsonl 809, claims_dev.jsonl 300
  (1,109 labelled claims), claims_test.jsonl 300 (unlabelled, excluded),
  corpus.jsonl 5,183 abstracts.  Paper: Wadden et al., EMNLP 2020
  (2020.emnlp-main.609).

Transport of the frozen Semantos instruments
--------------------------------------------
The cue lexicon (STRICT_RANK, STRICT_QUANT) is copied verbatim from
``cited_subset_audit.py`` (chosen on the kernel claims, not on any external
data).  Three further deterministic instruments are specified here once and
not fitted to any label:

1. **Cue triage screen.**
   * ``strict_tier1``  = STRICT_RANK AND STRICT_QUANT (the paper's rule).
   * ``strict_rank`` / ``strict_quant`` = the two frozen cue families.
   * ``ext_comparative`` = an *extended* comparative/directional family
     (RANK plus more-than/less-than/change words; exploratory, declared
     before running on the corpora).
   * ``ext_universal`` = an *extended* absolute/universal quantifier family
     (all/every/always/never/none/only/most/any/each/...; exploratory).
   * ``ext_cue_conjunction`` = both extended families.
2. **Deterministic numeric consistency gate** (verifier-gate analogue): a
   response (claim) is flagged when it contains at least one normalised
   numeral token that does not occur in the prompt context (abstracts cited).
   Normalisation strips thousands commas and trailing dots only.
3. **Evidence-attribution coverage** (coverage analogue): the fraction of
   the response's (claim's) content tokens (alphabetic, len>=3, not in a
   fixed English stopword list) that occur in the prompt context (cited
   abstracts).  The reported risk score is ``1 - coverage``.
4. **Baselines**: word count, numeral count, length above the corpus median.

RAGTruth endpoints (human labels, response level): any labelled span; any
conflict span (Evident or Subtle Conflict); evident conflict; any baseless
span (Evident or Subtle Baseless Info).  Span level: the four label types,
numeric-witness catch, lexical coverage, and the annotator's ``meta`` field
recording an explicit source quote (``Original:``).

SciFact endpoints (expert claim-level labels): CONTRADICT (evidence refutes;
``REFUTES`` in the paper, ``CONTRADICT`` in the released JSONL), NOT_SUPPORT
(CONTRADICT or NOT_ENOUGH_INFO / NEI), NEI, and CONTRADICT among evidenced
claims.  Citation structure: cited abstracts vs gold evidence abstracts.

Statistics: exact Clopper-Pearson 95% intervals, two-sided Fisher exact
tests, Mann-Whitney U normal-approximation p for AUROC (tie-corrected),
deterministic case-resampling bootstrap (B=200, seed 20270102) for AUROC/AP
intervals, and Holm-Bonferroni over the eight primary tests.

Usage::

    python3 external_ragtruth_scifact_r8.py                # recompute JSON from committed derived tables
    python3 external_ragtruth_scifact_r8.py --from-raw DIR # re-derive tables from raw downloads, verify, recompute
    python3 external_ragtruth_scifact_r8.py --fetch DIR    # download raw files from pinned URLs (network)

Output: results/external-r8/external-r8.json
"""
import argparse
import collections
import csv
import hashlib
import io
import json
import math
import random
import re
import sys
import tarfile
import urllib.request
from pathlib import Path

from cited_subset_tiers import fisher_two_sided  # noqa: F401  (small-n cross-check in tests)

HERE = Path(__file__).resolve().parent
RESULTS = HERE / 'results' / 'external-r8'
OUT_JSON = RESULTS / 'external-r8.json'
RAGT_RESP = RESULTS / 'ragtruth-response-derived.csv'
RAGT_SPAN = RESULTS / 'ragtruth-span-derived.csv'
SCIF_CLAIM = RESULTS / 'scifact-claim-derived.csv'

# --------------------------------------------------------------------------
# Pinned provenance of the two external corpora
# --------------------------------------------------------------------------
RAGTRUTH_COMMIT = 'c103204b9ce28d6bbad859304bf30de72b8ed8fe'
RAGTRUTH_BASE = ('https://raw.githubusercontent.com/ParticleMedia/RAGTruth/'
                 + RAGTRUTH_COMMIT + '/dataset/')
RAGTRUTH_FILES = {
    'response.jsonl': ('e4c2e4ac24fff676d8984cc61c35d791612fadc58015335d97dd632375e18073', 17790),
    'source_info.jsonl': ('0dffc26ea9f3c1c3d7c7e8336b56ef1646e3cec876edffcca3c9c624d12d578b', 2965),
}
SCIFACT_URL = 'https://scifact.s3-us-west-2.amazonaws.com/release/latest/data.tar.gz'
SCIFACT_TAR_SHA256 = '11c621288d41ac144d29b13b0f8503b3820b7d6e8b1f6ff24dff335c196d76be'
SCIFACT_SHA256 = {
    'claims_train.jsonl': 'f4c8fa82d8bd0653a9cc8d61a6ea48c25eacea64e90af5dbf390ebb1b74372f0',
    'claims_dev.jsonl': '86f0435d08fdb65d1aa41d1472684f57e6e71930626497bdf4d7a9ec1a632217',
    'corpus.jsonl': 'b8d6c89624cb2ed74dee8938effc4f5d8bd2086887880af8110d64be4ceade62',
}

# --------------------------------------------------------------------------
# Frozen deterministic rules (verbatim Semantos lexicons + declared extensions)
# --------------------------------------------------------------------------
STRICT_RANK = re.compile(
    r'\b(lowest|highest|lower|higher|better|worse|outperform\w*|'
    r'exceed\w*|above|below|superior|inferior)\b')
STRICT_QUANT = re.compile(
    r'(consistently|across all|all other|all four|any other|any s\d|'
    r'significantly|in all|every)')
EXT_COMPARATIVE = re.compile(
    r'\b(lowest|highest|lower|higher|better|worse|outperform\w*|'
    r'exceed\w*|above|below|superior|inferior|more than|less than|'
    r'greater|fewer|increas\w*|decreas\w*|reduc\w*|improv\w*|larger|'
    r'smaller|stronger|weaker|longer|shorter|faster|slower)\b')
EXT_UNIVERSAL = re.compile(
    r'\b(all|every|always|never|none|only|most|any|each|entire\w*|'
    r'universal\w*|without exception)\b')
NUM = re.compile(r'\d+(?:[.,]\d+)*')
WORD = re.compile(r"[A-Za-z][A-Za-z\-']+")
STOP = frozenset((
    'a an the and or but if then than that this these those of to in on for '
    'with by from as at is are was were be been being has have had do does '
    'did not no nor so such can could may might will would shall should it '
    'its their his her they them we our you your i he she who whom which '
    'what when where why how there here into over under about more most '
    'other some any each all every only also very much many few less least '
    'own same too s t just don d ll m o re ve y ain aren couldn didn doesn '
    'hadn hasn haven isn ma mightn mustn needn shan shouldn wasn weren won '
    'wouldn').split())

SPAN_CODE = {
    'Evident Conflict': 'EC',
    'Subtle Conflict': 'SC',
    'Evident Baseless Info': 'EBI',
    'Subtle Baseless Info': 'SBI',
}
SPAN_NAME = {v: k for k, v in SPAN_CODE.items()}
RAGT_RESP_COLS = ('resp_id', 'source_id', 'model', 'task', 'split', 'n_spans',
                  'n_ec', 'n_sc', 'n_ebi', 'n_sbi', 'word_count',
                  'numeral_count', 'unmatched_numeral_count', 'content_tokens',
                  'content_covered', 'strict_rank_count', 'strict_quant_count',
                  'ext_comparative_count', 'ext_universal_count')
RAGT_SPAN_COLS = ('resp_id', 'label_type', 'has_numeral', 'unmatched_numeral',
                  'content_tokens', 'covered_tokens', 'meta_quotes_original')
SCIF_COLS = ('claim_id', 'split', 'label', 'cited_docs', 'evidence_docs',
             'evidence_docs_in_cited', 'evidence_sentences', 'word_count',
             'numeral_count',
             'content_tokens', 'content_covered', 'strict_rank_count',
             'strict_quant_count', 'ext_comparative_count',
             'ext_universal_count')


def _nums(text):
    out = set()
    for m in NUM.finditer(text or ''):
        t = m.group(0).replace(',', '').rstrip('.')
        if t:
            out.add(t)
    return out


def _content(text):
    return {w.lower().strip("-'") for w in WORD.findall(text or '')
            if w.lower().strip("-'") not in STOP and len(w) >= 3}


def _flags(text):
    low = (text or '').lower()
    return (len(STRICT_RANK.findall(low)), len(STRICT_QUANT.findall(low)),
            len(EXT_COMPARATIVE.findall(low)), len(EXT_UNIVERSAL.findall(low)))


# --------------------------------------------------------------------------
# Raw -> derived tables
# --------------------------------------------------------------------------
def _find(raw, names):
    for pat in ([raw] + [raw / d for d in
                          ('dataset', 'RAGTruth/dataset', 'data', 'scifact/data',
                           'RAGTruth')]):
        if all((pat / n).is_file() for n in names):
            return pat
    raise FileNotFoundError(f'{names} not found under {raw}')


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def derive_ragtruth(raw):
    base = _find(raw, ('response.jsonl', 'source_info.jsonl'))
    src = {}
    for line in open(base / 'source_info.jsonl', encoding='utf-8'):
        if line.strip():
            d = json.loads(line)
            src[d['source_id']] = d
    prompt_nums = {sid: _nums(s['prompt']) for sid, s in src.items()}
    prompt_tok = {sid: _content(s['prompt']) for sid, s in src.items()}
    resp_rows, span_rows = [], []
    for line in open(base / 'response.jsonl', encoding='utf-8'):
        if not line.strip():
            continue
        r = json.loads(line)
        sid = r['source_id']
        pn, pt = prompt_nums[sid], prompt_tok[sid]
        text = r['response']
        rn = _nums(text)
        ct = _content(text)
        sr, sq, er, eu = _flags(text)
        counts = collections.Counter(lab['label_type'] for lab in r['labels'])
        for t in counts:
            assert t in SPAN_CODE, t
        resp_rows.append({
            'resp_id': r['id'], 'source_id': sid, 'model': r['model'],
            'task': src[sid]['task_type'], 'split': r['split'],
            'n_spans': len(r['labels']),
            'n_ec': counts.get('Evident Conflict', 0),
            'n_sc': counts.get('Subtle Conflict', 0),
            'n_ebi': counts.get('Evident Baseless Info', 0),
            'n_sbi': counts.get('Subtle Baseless Info', 0),
            'word_count': len(text.split()),
            'numeral_count': len(rn),
            'unmatched_numeral_count': len(rn - pn),
            'content_tokens': len(ct),
            'content_covered': len(ct & pt),
            'strict_rank_count': sr, 'strict_quant_count': sq,
            'ext_comparative_count': er, 'ext_universal_count': eu,
        })
        for lab in r['labels']:
            sn = _nums(lab['text'])
            sct = _content(lab['text'])
            meta = lab.get('meta') or ''
            span_rows.append({
                'resp_id': r['id'],
                'label_type': SPAN_CODE[lab['label_type']],
                'has_numeral': int(bool(sn)),
                'unmatched_numeral': int(bool(sn - pn)),
                'content_tokens': len(sct),
                'covered_tokens': len(sct & pt),
                'meta_quotes_original': int('Original:' in meta),
            })
    return resp_rows, span_rows


def derive_scifact(raw):
    base = _find(raw, ('claims_train.jsonl', 'claims_dev.jsonl', 'corpus.jsonl'))
    corpus_tok = {}
    n_corpus = 0
    for line in open(base / 'corpus.jsonl', encoding='utf-8'):
        if line.strip():
            d = json.loads(line)
            n_corpus += 1
            abstract = d['abstract']
            if not isinstance(abstract, str):
                abstract = ' '.join(abstract)
            corpus_tok[d['doc_id']] = _content(d['title'] + ' ' + abstract)
    rows = []
    for split in ('train', 'dev'):
        for line in open(base / f'claims_{split}.jsonl', encoding='utf-8'):
            if not line.strip():
                continue
            c = json.loads(line)
            ev = {int(k): v for k, v in c['evidence'].items()}
            if not ev:
                label = 'NEI'
            else:
                labs = {r['label'] for rs in ev.values() for r in rs}
                assert len(labs) == 1, (c['id'], labs)
                label = next(iter(labs))
                assert label in ('SUPPORT', 'CONTRADICT'), label
            text = c['claim']
            ct = _content(text)
            cited = sorted(set(int(x) for x in c['cited_doc_ids']))
            pt = set()
            for d in cited:
                pt |= corpus_tok[d]
            sr, sq, er, eu = _flags(text)
            rows.append({
                'claim_id': c['id'], 'split': split, 'label': label,
                'cited_docs': len(cited),
                'evidence_docs': len(ev),
                'evidence_docs_in_cited': len(set(ev) & set(cited)),
                'evidence_sentences': sum(len(r['sentences'])
                                          for rs in ev.values() for r in rs),
                'word_count': len(text.split()),
                'numeral_count': len(_nums(text)),
                'content_tokens': len(ct),
                'content_covered': len(ct & pt),
                'strict_rank_count': sr, 'strict_quant_count': sq,
                'ext_comparative_count': er, 'ext_universal_count': eu,
            })
    return rows, n_corpus


def _write_csv(path, cols, rows):
    buf = io.StringIO(newline='')
    w = csv.DictWriter(buf, fieldnames=list(cols), lineterminator='\n')
    w.writeheader()
    for r in rows:
        w.writerow(r)
    path.write_text(buf.getvalue(), encoding='utf-8')


def _read_csv(path):
    out = []
    for r in csv.DictReader(open(path, encoding='utf-8')):
        for k, v in list(r.items()):
            try:
                r[k] = int(v)
            except ValueError:
                pass
        out.append(r)
    return out


def fetch_raw(dest):
    """Download the two pinned corpora into dest (network)."""
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    rdir = dest / 'RAGTruth' / 'dataset'
    rdir.mkdir(parents=True, exist_ok=True)
    for name, (sha, _rows) in RAGTRUTH_FILES.items():
        p = rdir / name
        if not p.exists() or sha256_file(p) != sha:
            print('fetching', RAGTRUTH_BASE + name)
            urllib.request.urlretrieve(RAGTRUTH_BASE + name, p)
        assert sha256_file(p) == sha, f'{name}: sha256 mismatch'
    tar = dest / 'scifact_data.tar.gz'
    if not tar.exists() or sha256_file(tar) != SCIFACT_TAR_SHA256:
        print('fetching', SCIFACT_URL)
        urllib.request.urlretrieve(SCIFACT_URL, tar)
    assert sha256_file(tar) == SCIFACT_TAR_SHA256, 'scifact tarball sha256 mismatch'
    with tarfile.open(tar) as tf:
        tf.extractall(dest / 'scifact')
    for name, sha in SCIFACT_SHA256.items():
        p = dest / 'scifact' / 'data' / name
        assert sha256_file(p) == sha, f'{name}: sha256 mismatch'
    print('raw corpora verified into', dest)


# --------------------------------------------------------------------------
# Statistics helpers (pure Python; deterministic)
# --------------------------------------------------------------------------
def _r4(x):
    return None if x is None else round(x, 4)


def _p3(p):
    if p is None:
        return None
    if p <= 0:
        p = 1e-300
    return float(f'{p:.3e}')


def _betacf(a, b, x):
    maxit, eps, fpmin = 300, 3e-14, 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < fpmin:
        d = fpmin
    d = 1.0 / d
    h = d
    for m in range(1, maxit + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        de = d * c
        h *= de
        if abs(de - 1.0) < eps:
            break
    return h


def _betai(a, b, x):
    """Regularised incomplete beta I_x(a, b) (Numerical Recipes continued fraction)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    bt = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
                  + a * math.log(x) + b * math.log(1.0 - x))
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b


def _binom_tail_ge(k, n, p):
    """P(X >= k) for X ~ Binomial(n, p), stable for large n."""
    if k <= 0:
        return 1.0
    if p <= 0.0:
        return 0.0
    if p >= 1.0:
        return 1.0
    return _betai(k, n - k + 1, p)


def _binom_tail_le(k, n, p):
    """P(X <= k) for X ~ Binomial(n, p), stable for large n."""
    if k >= n:
        return 1.0
    if p <= 0.0:
        return 1.0
    if p >= 1.0:
        return 0.0
    return 1.0 - _betai(k + 1, n - k, p)


def _cp(k, n, alpha=0.05):
    """Exact two-sided Clopper-Pearson interval, stable for large n."""
    if n == 0:
        return [None, None]
    if k == 0:
        lo = 0.0
    else:
        a, b = 0.0, 1.0
        for _ in range(100):
            mid = (a + b) / 2.0
            if _binom_tail_ge(k, n, mid) < alpha / 2.0:
                a = mid
            else:
                b = mid
        lo = (a + b) / 2.0
    if k == n:
        hi = 1.0
    else:
        a, b = 0.0, 1.0
        for _ in range(100):
            mid = (a + b) / 2.0
            if _binom_tail_le(k, n, mid) > alpha / 2.0:
                a = mid
            else:
                b = mid
        hi = (a + b) / 2.0
    return [round(lo, 4), round(hi, 4)]


def _auroc(score, y):
    n1 = sum(y)
    n0 = len(y) - n1
    if n1 == 0 or n0 == 0:
        return None
    hist = {}
    for s, t in zip(score, y):
        c = hist.get(s)
        if c is None:
            hist[s] = [1, 0] if t else [0, 1]
        else:
            c[0 if t else 1] += 1
    u = 0.0
    below_neg = 0
    for s in sorted(hist):
        p, q = hist[s]
        u += p * (below_neg + 0.5 * q)
        below_neg += q
    return u / (n1 * n0)


def _ap(score, y):
    pos = sum(y)
    if pos == 0:
        return None
    hist = {}
    for s, t in zip(score, y):
        c = hist.get(s)
        if c is None:
            hist[s] = [1 if t else 0, 0 if t else 1]
        else:
            c[0 if t else 1] += 1
    tp = fp = 0
    prev_r = 0.0
    ap = 0.0
    for s in sorted(hist, reverse=True):
        p, q = hist[s]
        tp += p
        fp += q
        r = tp / pos
        ap += (r - prev_r) * (tp / (tp + fp))
        prev_r = r
    return ap


def _mw_p(score, y):
    """Two-sided Mann-Whitney U normal-approximation p for AUROC != 0.5."""
    n1 = sum(y)
    n0 = len(y) - n1
    n = len(y)
    if n1 == 0 or n0 == 0:
        return None
    paired = sorted(zip(score, y))
    rank_sum = 0.0
    tie = 0
    i = 0
    while i < n:
        j = i
        s = paired[i][0]
        while j + 1 < n and paired[j + 1][0] == s:
            j += 1
        t = j - i + 1
        tie += t ** 3 - t
        c1 = sum(paired[k][1] for k in range(i, j + 1))
        rank_sum += c1 * ((i + j) / 2.0 + 1.0)
        i = j + 1
    u = rank_sum - n1 * (n1 + 1) / 2.0
    mu = n1 * n0 / 2.0
    var = n1 * n0 / 12.0 * ((n + 1) - tie / (n * (n - 1)))
    if var <= 0:
        return 1.0
    z = (u - mu) / math.sqrt(var)
    return math.erfc(abs(z) / math.sqrt(2))


def _boot_ci(score, y, b=200, seed=20270102):
    rng = random.Random(seed)
    n = len(y)
    vals = []
    for _ in range(b):
        idx = [rng.randrange(n) for _ in range(n)]
        a = _auroc([score[i] for i in idx], [y[i] for i in idx])
        if a is not None:
            vals.append(a)
    vals.sort()
    if not vals:
        return [None, None]
    return [_r4(vals[int(0.025 * len(vals))]),
            _r4(vals[min(len(vals) - 1, int(0.975 * len(vals)))])]


def _mean_boot_ci(vals, b=200, seed=20270102):
    rng = random.Random(seed)
    n = len(vals)
    out = []
    for _ in range(b):
        out.append(sum(vals[rng.randrange(n)] for _ in range(n)) / n)
    out.sort()
    return [_r4(out[int(0.025 * len(out))]),
            _r4(out[min(len(out) - 1, int(0.975 * len(out)))])]


def _auroc_block(score, y):
    a = _auroc(score, y)
    return {'auroc': _r4(a), 'auroc_boot95': _boot_ci(score, y),
            'auroc_mw_p': _p3(_mw_p(score, y)),
            'ap': _r4(_ap(score, y)),
            'positives': sum(y), 'n': len(y),
            'base_rate': _r4(sum(y) / len(y))}


def _or(a, b, c, d):
    if b == 0 or c == 0:
        return None if a * d == 0 else 'inf'
    return round(a * d / (b * c), 3)


def binary_metrics(rows, flag_fn, y_fn):
    tp = fp = fn = tn = 0
    for r in rows:
        f, y = bool(flag_fn(r)), bool(y_fn(r))
        if f and y:
            tp += 1
        elif f:
            fp += 1
        elif y:
            fn += 1
        else:
            tn += 1
    flagged = tp + fp
    pos = tp + fn
    neg = fp + tn
    prec = tp / flagged if flagged else None
    rec = tp / pos if pos else None
    spec = tn / neg if neg else None
    f1 = (2 * prec * rec / (prec + rec)
          if prec is not None and rec is not None and (prec + rec) > 0
          else None)
    bacc = ((rec + spec) / 2.0 if rec is not None and spec is not None else None)
    return {
        'flagged': flagged, 'flag_rate': _r4(flagged / len(rows)),
        'tp': tp, 'fp': fp, 'fn': fn, 'tn': tn,
        'precision': _r4(prec), 'precision_cp95': _cp(tp, flagged),
        'recall': _r4(rec), 'recall_cp95': _cp(tp, pos),
        'specificity': _r4(spec), 'specificity_cp95': _cp(tn, neg),
        'f1': _r4(f1), 'balanced_accuracy': _r4(bacc),
        'fisher_p': _p3(_fisher_p(tp, flagged, fn, fn + tn)) if pos and neg else None,
        'odds_ratio': _or(tp, fp, fn, tn),
    }


def _fisher_p(a, n1, b, n2):
    """Two-sided Fisher exact p for a/n1 vs b/n2, log-space (stable for large n).

    Same two-sided convention (sum of tables no more likely than observed) as
    cited_subset_tiers.fisher_two_sided, which overflows for n > ~10^4.
    """
    N = n1 + n2
    col1 = a + b
    col2 = N - col1
    if n1 == 0 or n2 == 0 or col1 == 0 or col2 == 0:
        return 1.0
    lo = max(0, n1 - col2)
    hi = min(n1, col1)
    if not (lo <= a <= hi):
        return None

    def logpmf(x):
        return (math.lgamma(col1 + 1) - math.lgamma(x + 1) - math.lgamma(col1 - x + 1)
                + math.lgamma(col2 + 1) - math.lgamma(n1 - x + 1)
                - math.lgamma(col2 - n1 + x + 1)
                - (math.lgamma(N + 1) - math.lgamma(n1 + 1) - math.lgamma(n2 + 1)))

    lp_obs = logpmf(a)
    thr = lp_obs + 1e-9
    total = 0.0
    for x in range(lo, hi + 1):
        lp = logpmf(x)
        if lp <= thr:
            total += math.exp(lp - lp_obs)
    return min(1.0, total * math.exp(lp_obs))


def _holm(pvals):
    """Holm-Bonferroni adjusted p values for a dict of raw p values."""
    items = sorted(pvals.items(), key=lambda kv: kv[1])
    m = len(items)
    adj = {}
    running = 0.0
    for i, (k, p) in enumerate(items):
        running = max(running, min(1.0, p * (m - i)))
        adj[k] = _p3(running)
    return adj


# --------------------------------------------------------------------------
# Detectors (row -> bool) on the derived tables
# --------------------------------------------------------------------------
def _ragt_detectors():
    return {
        'strict_tier1': lambda r: r['strict_rank_count'] > 0 and r['strict_quant_count'] > 0,
        'strict_rank': lambda r: r['strict_rank_count'] > 0,
        'strict_quant': lambda r: r['strict_quant_count'] > 0,
        'ext_comparative': lambda r: r['ext_comparative_count'] > 0,
        'ext_universal': lambda r: r['ext_universal_count'] > 0,
        'ext_cue_conjunction': lambda r: r['ext_comparative_count'] > 0 and r['ext_universal_count'] > 0,
        'numeric_mismatch_gate': lambda r: r['unmatched_numeral_count'] > 0,
        'numeral_present': lambda r: r['numeral_count'] > 0,
    }


def _ragt_endpoints():
    return {
        'any_hallucination': lambda r: r['n_spans'] > 0,
        'any_conflict': lambda r: (r['n_ec'] + r['n_sc']) > 0,
        'evident_conflict': lambda r: r['n_ec'] > 0,
        'any_baseless': lambda r: (r['n_ebi'] + r['n_sbi']) > 0,
    }


def _scif_detectors():
    return {
        'strict_tier1': lambda r: r['strict_rank_count'] > 0 and r['strict_quant_count'] > 0,
        'strict_rank': lambda r: r['strict_rank_count'] > 0,
        'strict_quant': lambda r: r['strict_quant_count'] > 0,
        'ext_comparative': lambda r: r['ext_comparative_count'] > 0,
        'ext_universal': lambda r: r['ext_universal_count'] > 0,
        'ext_cue_conjunction': lambda r: r['ext_comparative_count'] > 0 and r['ext_universal_count'] > 0,
        'numeric_claim': lambda r: r['numeral_count'] > 0,
        'multisource_claim': lambda r: r['cited_docs'] > 1,
    }


def _scif_endpoints():
    return {
        'contradict': lambda r: r['label'] == 'CONTRADICT',
        'not_support': lambda r: r['label'] != 'SUPPORT',
        'nei': lambda r: r['label'] == 'NEI',
        'contradict_among_evidenced': lambda r: r['label'] == 'CONTRADICT',
    }


# --------------------------------------------------------------------------
# Evaluation from committed derived tables (no network, no raw files)
# --------------------------------------------------------------------------
def evaluate():
    ragt = _read_csv(RAGT_RESP)
    spans = _read_csv(RAGT_SPAN)
    scif = _read_csv(SCIF_CLAIM)
    assert len(ragt) == 17790 and len(spans) == 14289 and len(scif) == 1109

    # ---------------- RAGTruth ----------------
    ep = _ragt_endpoints()
    det = _ragt_detectors()
    median_wc = sorted(r['word_count'] for r in ragt)[len(ragt) // 2]
    det['length_above_median'] = lambda r, m=median_wc: r['word_count'] > m
    ragt_test = [r for r in ragt if r['split'] == 'test']

    base_rates = {}
    for name, f in ep.items():
        k = sum(1 for r in ragt if f(r))
        base_rates[name] = {'positives': k, 'n': len(ragt),
                            'rate': _r4(k / len(ragt)), 'cp95': _cp(k, len(ragt))}
    base_rates_test = {}
    for name, f in ep.items():
        k = sum(1 for r in ragt_test if f(r))
        base_rates_test[name] = {'positives': k, 'n': len(ragt_test),
                                 'rate': _r4(k / len(ragt_test)),
                                 'cp95': _cp(k, len(ragt_test))}

    resp_det = {}
    for dname, dfn in det.items():
        resp_det[dname] = {}
        for ename, efn in ep.items():
            resp_det[dname][ename] = binary_metrics(ragt, dfn, efn)
    resp_det_test = {}
    for dname, dfn in det.items():
        resp_det_test[dname] = {
            'any_hallucination': binary_metrics(ragt_test, dfn, ep['any_hallucination'])}

    def cov_score(r):
        c = r['content_tokens']
        return 1.0 - (r['content_covered'] / c if c else 0.0)

    resp_scores = {
        'one_minus_lexical_coverage': cov_score,
        'word_count': lambda r: r['word_count'],
        'numeral_count': lambda r: r['numeral_count'],
        'unmatched_numeral_count': lambda r: r['unmatched_numeral_count'],
        'ext_comparative_count': lambda r: r['ext_comparative_count'],
        'strict_cue_count': lambda r: r['strict_rank_count'] + r['strict_quant_count'],
        'ext_universal_count': lambda r: r['ext_universal_count'],
    }
    resp_cont = {}
    for sname, sfn in resp_scores.items():
        resp_cont[sname] = {}
        for ename in ('any_hallucination', 'any_conflict'):
            y = [int(ep[ename](r)) for r in ragt]
            resp_cont[sname][ename] = _auroc_block([sfn(r) for r in ragt], y)
        yt = [int(ep['any_hallucination'](r)) for r in ragt_test]
        resp_cont[sname]['any_hallucination_test_split'] = _auroc_block(
            [sfn(r) for r in ragt_test], yt)

    by_task = {}
    for task in ('QA', 'Data2txt', 'Summary'):
        sub = [r for r in ragt if r['task'] == task]
        blk = {'n': len(sub),
               'base_rate_any': _r4(sum(1 for r in sub if ep['any_hallucination'](r)) / len(sub)),
               'base_rate_conflict': _r4(sum(1 for r in sub if ep['any_conflict'](r)) / len(sub))}
        for dname in ('numeric_mismatch_gate', 'ext_comparative', 'strict_rank',
                      'ext_universal', 'length_above_median'):
            blk[dname] = {
                en: binary_metrics(sub, det[dname], ep[en])
                for en in ('any_hallucination', 'any_conflict')}
        by_task[task] = blk

    by_model = {}
    for model in sorted({r['model'] for r in ragt}):
        sub = [r for r in ragt if r['model'] == model]
        blk = {'n': len(sub),
               'base_rate_any': _r4(sum(1 for r in sub if ep['any_hallucination'](r)) / len(sub))}
        for dname in ('numeric_mismatch_gate', 'ext_comparative', 'strict_rank'):
            blk[dname] = {'any_hallucination': binary_metrics(
                sub, det[dname], ep['any_hallucination'])}
        by_model[model] = blk

    # span level
    span_types = list(SPAN_CODE.values())
    span_level = {'total_spans': len(spans), 'by_type': {}}
    for code in span_types:
        sub = [s for s in spans if s['label_type'] == code]
        n = len(sub)
        num = sum(s['has_numeral'] for s in sub)
        unm = sum(s['unmatched_numeral'] for s in sub)
        withc = [s for s in sub if s['content_tokens'] > 0]
        covs = sorted(s['covered_tokens'] / s['content_tokens'] for s in withc)
        quote = sum(s['meta_quotes_original'] for s in sub)
        span_level['by_type'][SPAN_NAME[code]] = {
            'spans': n,
            'spans_with_numeral': num, 'share_with_numeral': _r4(num / n),
            'numeric_witness_catch': unm, 'numeric_witness_catch_share': _r4(unm / n),
            'numeric_witness_catch_cp95': _cp(unm, n),
            'spans_with_content': len(withc),
            'mean_coverage': _r4(sum(covs) / len(covs)) if covs else None,
            'median_coverage': _r4(covs[len(covs) // 2]) if covs else None,
            'share_coverage_lt_half': _r4(sum(1 for c in covs if c < 0.5) / len(covs)) if covs else None,
            'meta_quotes_original': quote, 'meta_quotes_original_share': _r4(quote / n),
            'meta_quotes_original_cp95': _cp(quote, n),
        }

    def _cov_auc(type_a, type_b):
        sub = [s for s in spans if s['label_type'] in type_a + type_b and s['content_tokens'] > 0]
        y = [1 if s['label_type'] in type_a else 0 for s in sub]
        sc = [s['covered_tokens'] / s['content_tokens'] for s in sub]
        return _auroc_block(sc, y)

    span_conflict_auc = _cov_auc(['EC', 'SC'], ['EBI', 'SBI'])
    span_ec_auc = _cov_auc(['EC'], ['EBI'])
    span_conflict_auc['direction'] = 'score = lexical coverage; positive = conflict (EC/SC) vs baseless (EBI/SBI)'
    span_ec_auc['direction'] = 'score = lexical coverage; positive = Evident Conflict vs Evident Baseless'

    # ---------------- SciFact ----------------
    sep = _scif_endpoints()
    sdet = _scif_detectors()
    smed = sorted(r['word_count'] for r in scif)[len(scif) // 2]
    sdet['length_above_median'] = lambda r, m=smed: r['word_count'] > m

    scif_base = {}
    for name, f in sep.items():
        rows = [r for r in scif if (r['label'] != 'NEI')] if name == 'contradict_among_evidenced' else scif
        k = sum(1 for r in rows if f(r))
        scif_base[name] = {'positives': k, 'n': len(rows),
                           'rate': _r4(k / len(rows)), 'cp95': _cp(k, len(rows))}
    scif_det = {}
    for dname, dfn in sdet.items():
        scif_det[dname] = {}
        for ename, efn in sep.items():
            rows = [r for r in scif if r['label'] != 'NEI'] if ename == 'contradict_among_evidenced' else scif
            scif_det[dname][ename] = binary_metrics(rows, dfn, efn)

    def s_cov(r):
        c = r['content_tokens']
        return 1.0 - (r['content_covered'] / c if c else 0.0)

    scif_scores = {
        'one_minus_lexical_coverage': s_cov,
        'word_count': lambda r: r['word_count'],
        'numeral_count': lambda r: r['numeral_count'],
        'ext_comparative_count': lambda r: r['ext_comparative_count'],
        'strict_cue_count': lambda r: r['strict_rank_count'] + r['strict_quant_count'],
    }
    scif_cont = {}
    for sname, sfn in scif_scores.items():
        scif_cont[sname] = {}
        for ename, efn in sep.items():
            rows = [r for r in scif if r['label'] != 'NEI'] if ename == 'contradict_among_evidenced' else scif
            scif_cont[sname][ename] = _auroc_block([sfn(r) for r in rows],
                                                   [int(efn(r)) for r in rows])

    # coverage summary by label
    cov_by_label = {}
    for label in ('SUPPORT', 'CONTRADICT', 'NEI'):
        covs = sorted(r['content_covered'] / r['content_tokens']
                      for r in scif if r['label'] == label and r['content_tokens'] > 0)
        mean = sum(covs) / len(covs)
        cov_by_label[label] = {
            'claims': len(covs), 'mean_coverage': _r4(mean),
            'median_coverage': _r4(covs[len(covs) // 2]),
            'share_coverage_lt_half': _r4(sum(1 for c in covs if c < 0.5) / len(covs)),
            'mean_boot95': _mean_boot_ci(covs),
        }

    # citation structure
    cited_pairs = sum(r['cited_docs'] for r in scif)
    ev_docs_pairs = sum(r['evidence_docs'] for r in scif)
    evidenced = [r for r in scif if r['evidence_docs'] > 0]
    extra_cites = sum(1 for r in evidenced if r['cited_docs'] > r['evidence_docs'])
    nei = [r for r in scif if r['label'] == 'NEI']
    cite_struct = {
        'cited_claim_abstract_pairs': cited_pairs,
        'expert_evidence_pairs': ev_docs_pairs,
        'cited_without_expert_evidence_pairs': cited_pairs - ev_docs_pairs,
        'evidence_share_of_cited_pairs': _r4(ev_docs_pairs / cited_pairs),
        'claims_with_evidence': len(evidenced),
        'evidence_doc_pairs_in_cited': sum(r['evidence_docs_in_cited'] for r in evidenced),
        'evidenced_claims_with_evidence_doc_in_cited': sum(
            1 for r in evidenced if r['evidence_docs_in_cited'] == r['evidence_docs']),
        'evidenced_claims_citing_extra_abstracts': extra_cites,
        'nei_claims': len(nei),
        'nei_claims_citing_at_least_one_abstract': sum(1 for r in nei if r['cited_docs'] > 0),
        'cited_docs_distribution': {str(k): v for k, v in sorted(collections.Counter(
            r['cited_docs'] for r in scif).items())},
    }

    # ---------------- Primary tests and Holm ----------------
    primary_raw = {
        'ragtruth_numeric_gate_vs_any_hallucination':
            resp_det['numeric_mismatch_gate']['any_hallucination']['fisher_p'],
        'ragtruth_strict_rank_vs_any_hallucination':
            resp_det['strict_rank']['any_hallucination']['fisher_p'],
        'ragtruth_lexical_coverage_auroc_any_hallucination':
            resp_cont['one_minus_lexical_coverage']['any_hallucination']['auroc_mw_p'],
        'ragtruth_lexical_coverage_auroc_conflict_vs_baseless':
            span_conflict_auc['auroc_mw_p'],
        'scifact_ext_comparative_vs_contradict':
            scif_det['ext_comparative']['contradict']['fisher_p'],
        'scifact_ext_comparative_vs_not_support':
            scif_det['ext_comparative']['not_support']['fisher_p'],
        'scifact_numeric_claim_vs_nei':
            scif_det['numeric_claim']['nei']['fisher_p'],
        'scifact_lexical_coverage_auroc_nei':
            scif_cont['one_minus_lexical_coverage']['nei']['auroc_mw_p'],
    }
    primary_holm = _holm(primary_raw)

    doc = {
        'source': ('external public corpora only: RAGTruth (ParticleMedia/RAGTruth @ '
                   + RAGTRUTH_COMMIT + ', MIT) and SciFact (allenai official release, CC BY-NC 2.0); '
                   'no new label, model call or observation; derived feature tables committed, raw text not redistributed'),
        'provenance': {
            'ragtruth': {
                'dataset': 'ParticleMedia/RAGTruth', 'license': 'MIT',
                'github_commit': RAGTRUTH_COMMIT,
                'paper': 'Niu et al., ACL 2024 (2024.acl-long.585), doi:10.18653/v1/2024.acl-long.585',
                'source_files': {
                    name: {'url': RAGTRUTH_BASE + name, 'sha256': sha, 'rows': rows}
                    for name, (sha, rows) in RAGTRUTH_FILES.items()},
                'hf_mirror': 'wandb/RAGTruth-processed rev eb4f4b9d1b68eb7092d3e1a61c0cd82d9808737b (not used; processed parquet)',
            },
            'scifact': {
                'dataset': 'allenai/scifact', 'license': 'CC BY-NC 2.0',
                'tar_url': SCIFACT_URL, 'tar_sha256': SCIFACT_TAR_SHA256,
                'tar_checksum_source': 'allenai/scifact dataset_infos.json (download_checksums)',
                'source_files': {name: {'sha256': sha} for name, sha in SCIFACT_SHA256.items()},
                'paper': 'Wadden et al., EMNLP 2020 (2020.emnlp-main.609), doi:10.18653/v1/2020.emnlp-main.609',
            },
            'derived_tables': {
                'ragtruth-response-derived.csv': {
                    'rows': len(ragt), 'bytes': RAGT_RESP.stat().st_size,
                    'sha256': sha256_file(RAGT_RESP)},
                'ragtruth-span-derived.csv': {
                    'rows': len(spans), 'bytes': RAGT_SPAN.stat().st_size,
                    'sha256': sha256_file(RAGT_SPAN)},
                'scifact-claim-derived.csv': {
                    'rows': len(scif), 'bytes': SCIF_CLAIM.stat().st_size,
                    'sha256': sha256_file(SCIF_CLAIM)},
            },
        },
        'frozen_rules': {
            'strict_rank': STRICT_RANK.pattern,
            'strict_quant': STRICT_QUANT.pattern,
            'ext_comparative': EXT_COMPARATIVE.pattern,
            'ext_universal': EXT_UNIVERSAL.pattern,
            'numeral_normalisation': 'regex \\d+(?:[.,]\\d+)*, strip thousands commas and trailing dot',
            'content_token': "lowercase [A-Za-z][A-Za-z\\-']+ length>=3 minus fixed English stopword list",
            'coverage_risk_score': '1 - (content tokens found in prompt/cited abstracts)/(content tokens)',
        },
        'ragtruth': {
            'corpus': {
                'responses': len(ragt),
                'sources': len({r['source_id'] for r in ragt}),
                'splits': dict(sorted(collections.Counter(r['split'] for r in ragt).items())),
                'tasks': dict(sorted(collections.Counter(r['task'] for r in ragt).items())),
                'models': dict(sorted(collections.Counter(r['model'] for r in ragt).items())),
                'responses_with_any_label': sum(1 for r in ragt if r['n_spans'] > 0),
                'responses_clean': sum(1 for r in ragt if r['n_spans'] == 0),
                'spans_total': len(spans),
                'spans_by_type': dict(sorted(collections.Counter(
                    SPAN_NAME[s['label_type']] for s in spans).items())),
                'median_word_count': median_wc,
            },
            'response_level': {
                'base_rates': base_rates,
                'base_rates_test_split': base_rates_test,
                'detectors': resp_det,
                'detectors_test_split_any': resp_det_test,
                'continuous_scores': resp_cont,
                'by_task': by_task,
                'by_model': by_model,
            },
            'span_level': {
                'by_type': span_level['by_type'],
                'total_spans': span_level['total_spans'],
                'coverage_auroc_conflict_any_vs_baseless_any': span_conflict_auc,
                'coverage_auroc_evident_conflict_vs_evident_baseless': span_ec_auc,
            },
            'witness_bridge': {
                'evident_conflict_spans': span_level['by_type']['Evident Conflict']['spans'],
                'annotator_meta_quotes_source': span_level['by_type']['Evident Conflict']['meta_quotes_original'],
                'annotator_meta_quotes_source_share': span_level['by_type']['Evident Conflict']['meta_quotes_original_share'],
                'annotator_meta_quotes_source_cp95': span_level['by_type']['Evident Conflict']['meta_quotes_original_cp95'],
                'subtle_conflict_spans': span_level['by_type']['Subtle Conflict']['spans'],
                'subtle_conflict_meta_quotes_source': span_level['by_type']['Subtle Conflict']['meta_quotes_original'],
                'responses_with_evident_conflict': base_rates['evident_conflict']['positives'],
                'numeric_witness_catch_evident_conflict':
                    span_level['by_type']['Evident Conflict']['numeric_witness_catch'],
                'numeric_witness_catch_evident_conflict_share':
                    span_level['by_type']['Evident Conflict']['numeric_witness_catch_share'],
            },
        },
        'scifact': {
            'corpus': {
                'claims_total': 1409, 'labelled_claims': len(scif),
                'unlabelled_test_claims_excluded': 300,
                'corpus_abstracts': 5183,
                'splits': dict(sorted(collections.Counter(r['split'] for r in scif).items())),
                'labels': {k: sum(1 for r in scif if r['label'] == k)
                           for k in ('SUPPORT', 'CONTRADICT', 'NEI')},
                'median_word_count': smed,
            },
            'base_rates': scif_base,
            'detectors': scif_det,
            'continuous_scores': scif_cont,
            'lexical_coverage_by_label': cov_by_label,
            'citation_structure': cite_struct,
        },
        'primary_tests': {
            'raw_p': primary_raw,
            'holm_adjusted_p': primary_holm,
            'holm_rejected_at_0.05': {k: bool(primary_holm[k] < 0.05) for k in primary_raw},
            'note': ('Holm-Bonferroni over the eight pre-specified primary tests; '
                     'all other numbers are secondary/exploratory and reported descriptively. '
                     'AUROC p values are tie-corrected Mann-Whitney normal approximations; '
                     'binary tests are two-sided Fisher exact tests on the detector flag.'),
        },
        'bootstrap': {'replicates': 200, 'seed': 20270102,
                      'scheme': 'case resampling with replacement, percentile interval'},
    }
    return doc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--fetch', metavar='DIR', help='download raw corpora into DIR (network)')
    ap.add_argument('--from-raw', metavar='DIR', help='re-derive tables from raw corpora in DIR, verify against committed tables')
    ap.add_argument('--write-json', action='store_true', help='write results/external-r8/external-r8.json')
    a = ap.parse_args()
    if a.fetch:
        fetch_raw(a.fetch)
    if a.from_raw:
        raw = Path(a.from_raw)
        # verify pinned raw files
        base = _find(raw, ('response.jsonl', 'source_info.jsonl'))
        for name, (sha, rows) in RAGTRUTH_FILES.items():
            assert sha256_file(base / name) == sha, name
            assert sum(1 for l in open(base / name, encoding='utf-8') if l.strip()) == rows
        sbase = _find(raw, ('claims_train.jsonl', 'claims_dev.jsonl', 'corpus.jsonl'))
        for name, sha in SCIFACT_SHA256.items():
            assert sha256_file(sbase / name) == sha, name
        resp_rows, span_rows = derive_ragtruth(raw)
        scif_rows, _ = derive_scifact(raw)
        for path, cols, rows in ((RAGT_RESP, RAGT_RESP_COLS, resp_rows),
                                 (RAGT_SPAN, RAGT_SPAN_COLS, span_rows),
                                 (SCIF_CLAIM, SCIF_COLS, scif_rows)):
            buf = io.StringIO(newline='')
            w = csv.DictWriter(buf, fieldnames=list(cols), lineterminator='\n')
            w.writeheader()
            for r in rows:
                w.writerow(r)
            text = buf.getvalue()
            if path.exists() and path.read_text(encoding='utf-8') != text:
                print('derived table differs from committed:', path.name)
                print('  re-run with the same raw files or inspect provenance')
                raise SystemExit(1)
            if not path.exists():
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding='utf-8')
            print('verified', path.name, len(rows), 'rows')
    doc = evaluate()
    if a.write_json:
        OUT_JSON.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
        print('wrote', OUT_JSON)
    return doc


if __name__ == '__main__':
    main()
