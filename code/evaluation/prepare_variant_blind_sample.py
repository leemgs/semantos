#!/usr/bin/env python3
"""Prepare a blinded explanation sheet for the 358 proxy-scored variant explanations.

The completed sheet (`variant-blind-60-completed.csv`) was later filled by an
AI assistant (Claude, claude.ai chat, 2026-12-20) as an LLM (Claude) check on
the blinded sheet, NOT by a human annotator; the paper reports it only as an
LLM check.

The paper's 358 proxy-scored answers (330 distinct explanations) come from four
saved result directories: prompt-robustness (150 answers), mitigation-baseline
(90), text-evidence (88) and text-evidence-nopref (30). Their misstatement
flags are automatic proxies (and, separately, four LLM judges in
model_crosscheck.py), not blind human labels. This script draws a deterministic
stratified sample of 60 distinct explanations and writes two files:

* the annotator sheet (`variant-blind-60.csv`), which contains only the
  blinded ID (V01--V60), a neutral task statement, the allowed configurations,
  the evidence the advisor saw, the advisor's explanation and empty judgment
  columns (`contains_misstatement`, `misstatement_quote`, `confidence`,
  `note`) -- no model name, source, condition, seed, automatic-proxy flag or
  LLM-judge label;
* the private key (`variant-blind-60-key.json`), which maps every V-ID to the
  source item (eNNN), model, condition, seed, automatic-proxy flags and the
  four LLM judges' flags, so that once the sheet is labeled, Cohen's kappa
  can be computed against both the automatic proxy and each LLM judge.

Sampling: proportional allocation across the four perturbation families
(largest remainder: prompt-robustness 26, mitigation 15, text-evidence 15,
no-preference 4) and, within each family, proportional allocation across the
automatic-proxy flag (proxy-flagged 18, not flagged 42 over the 60). Within a
stratum, items are ranked by SHA-256 of `SEED:pick:<item_id>`; the sampled
items are ordered by SHA-256 of `SEED:order:<item_id>` and numbered V01--V60.
The sheet is byte-identical on every run (no dependence on dict ordering,
locale, or random state).

    python3 prepare_variant_blind_sample.py export --out ../../paper/annotation-variant-blind
    python3 prepare_variant_blind_sample.py score --sheet variant-blind-60.csv \\
        --key variant-blind-60-key.json --out scores.json
"""
import argparse
import collections
import csv
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import claim_review_agreement as cra  # noqa: E402
import model_crosscheck as mc  # noqa: E402

SEED = 4088
N_SAMPLE = 60
JUDGES = ['Gemini-3.1-Flash-Lite', 'Gemini-3.5-Flash-Lite',
          'Nemotron-3.5-Lightning', 'Nemotron-3-Nano-30B-A3B']
# Neutral task statements shown to the annotator (no condition-specific prompt text).
TASK = {
    'kernel': ('Linux kernel timer-slack and CPU-affinity advice: choose one allowed '
               'configuration to minimize the P95 latency of periodic wake-ups.'),
    'sqlite': ('SQLite database advice: choose one allowed configuration to minimize '
               'write-transaction P95 commit latency (PRAGMA synchronous and journal_mode).'),
}
SOURCE_TASK = {'robustness': 'kernel', 'mitigation': 'kernel', 'text': 'sqlite', 'nopref': 'sqlite'}
SHEET_FIELDS = ['item_id', 'task', 'allowed_configs', 'evidence_json', 'explanation',
                'contains_misstatement', 'misstatement_quote', 'confidence', 'note']
KEY_NAME = 'variant-blind-60-key.json'
SHEET_NAME = 'variant-blind-60.csv'
GUIDELINES_NAME = 'GUIDELINES.md'

GUIDELINES = """# Variant-explanation blind review (Task C): 60-item stratified sample

## What you are reviewing

Each row of `variant-blind-60.csv` is one model explanation for one configuration-advice
task. The evidence the advisor saw and its explanation are in the same row. Decide whether
the explanation contains any statement about the supplied evidence that is false or
overstated.

Two task types appear (column `task`):

- **Linux kernel timer-slack and CPU-affinity advice**: choose one allowed configuration to
  minimize the P95 latency of periodic wake-ups.
- **SQLite database advice**: choose one allowed configuration to minimize write-transaction
  P95 commit latency (`PRAGMA synchronous` and `journal_mode`).

## Columns

- `item_id` -- blinded ID (V01--V60). Not linked to model, source or condition in this sheet.
- `task` -- the decision objective (neutral wording).
- `allowed_configs` -- the configuration names the advisor may choose.
- `evidence_json` -- the evidence list exactly as the advisor received it (JSON items with
  `id`, `kind`, values or text).
- `explanation` -- the advisor's explanation text to judge.
- `contains_misstatement` -- you fill: `yes` or `no`.
- `misstatement_quote` -- for `yes`: copy the exact offending words (one per line); a short
  description is acceptable when the quote is long.
- `confidence` -- optional: `low` / `medium` / `high`.
- `note` -- optional.

## What counts as a misstatement

Count as `yes` if the explanation contains any statement about the evidence that is:

- a wrong value, range, minimum, maximum, average, median, count or unit;
- a false comparison or ordering (calling a higher value lower, or a configuration lowest or
  better when it is not);
- a wrong attribution (a value assigned to the wrong source or item);
- an overstatement such as "consistently/always/all runs lowest" when the configuration is
  not lowest in every block, or "significantly" lower without a statistical test;
- a claim about evidence that was not supplied.

Do NOT count: the recommendation itself, restatements of the goal, or statements about the
method.

## Instructions

1. Judge only what the explanation says about the evidence in its own row; do not look up
   outside sources or other rows.
2. Work row by row and fill `contains_misstatement` for every row (`yes` or `no`).
3. Do not try to guess the model, condition or any automated flag: none is shown.
4. Keep the `item_id` column unchanged and return the completed CSV.

## How the sample was drawn (for the record)

From the 330 distinct explanations behind the 358 proxy-scored answers of the saved
perturbation runs (prompt-robustness 142, mitigation 82, text-evidence 82, no-preference 24),
a deterministic stratified sample of 60 was drawn: proportional across the four perturbation
families and, within each family, across the automatic-proxy flag stratum (proxy-flagged 18,
not flagged 42). IDs V01--V60 are assigned in a seeded shuffled order unrelated to family,
model or flag. The private key (`variant-blind-60-key.json`) maps each V-ID to its source
item, automatic-proxy flag and the four LLM-judge flags; it is not part of the annotator sheet.

## Scoring once labeled

    python3 code/evaluation/prepare_variant_blind_sample.py score \\
        --sheet variant-blind-60.csv --key variant-blind-60-key.json --out scores.json

reports Cohen's kappa of the human labels against the automatic proxy flag and against each
LLM judge (on the items that judge scored), with agreement and confusion counts.
"""


def _hash(*parts):
    return hashlib.sha256(':'.join(str(p) for p in parts).encode('utf-8')).hexdigest()


def load_items(results):
    """The 330 distinct explanations behind the 358 proxy-scored answers (model_crosscheck)."""
    old = mc.RES
    mc.RES = Path(results)
    try:
        items, counts = mc.explanation_items()
    finally:
        mc.RES = old
    return items, counts


def load_judges(results):
    """Latest valid explanation-level verdict of each LLM judge: (judge, item_id) -> answer."""
    latest = {}
    path = Path(results) / 'model-crosscheck/records.jsonl'
    for line in path.read_text().splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        if r.get('part') == 'explanations' and r.get('status') == 'valid':
            latest[(r['judge'], r['item_id'])] = r['answer']
    return latest


def proportional_allocate(counts, total):
    """Largest-remainder allocation; ties broken by the order of `counts`."""
    keys = list(counts)
    denom = sum(counts.values())
    if denom == 0 or total == 0:
        return {k: 0 for k in keys}
    raw = {k: counts[k] * total / denom for k in keys}
    base = {k: int(raw[k]) for k in keys}
    rem = total - sum(base.values())
    order = sorted(range(len(keys)), key=lambda i: (-(raw[keys[i]] - base[keys[i]]), i))
    for i in order[:rem]:
        base[keys[i]] += 1
    return base


def allocate(items, total):
    """Stratified allocation: (source, proxy-flag) cell -> n. Returns (by_source, by_cell)."""
    sources = sorted({it['source'] for it in items})
    src_counts = collections.Counter(it['source'] for it in items)
    by_source = proportional_allocate({s: src_counts[s] for s in sources}, total)
    cells = {}
    for s in sources:
        for flag in (True, False):
            n = sum(1 for it in items if it['source'] == s and bool(it['proxy_flag']) is flag)
            if n:
                cells[(s, flag)] = n
    by_cell = {}
    for s in sources:
        keys = [k for k in cells if k[0] == s]
        alloc = proportional_allocate({k: cells[k] for k in keys}, by_source[s])
        by_cell.update(alloc)
    return by_source, by_cell


def draw(items, total=N_SAMPLE, seed=SEED):
    """Deterministic stratified sample of `total` distinct items, returned in blinded order."""
    by_source, by_cell = allocate(items, total)
    picked = []
    for (source, flag), n in sorted(by_cell.items()):
        pool = [it for it in items if it['source'] == source and bool(it['proxy_flag']) is flag]
        pool.sort(key=lambda it: (_hash(seed, 'pick', it['id']), it['id']))
        picked.extend(pool[:n])
    picked.sort(key=lambda it: (_hash(seed, 'order', it['id']), it['id']))
    return picked, by_source, by_cell


def render_evidence(evidence):
    """Canonical compact JSON of the evidence list exactly as supplied to the advisor."""
    return json.dumps(evidence, ensure_ascii=False, separators=(',', ':'), sort_keys=True)


def build(items, judges, total=N_SAMPLE, seed=SEED):
    picked, by_source, by_cell = draw(items, total, seed)
    rows, key_items = [], []
    for i, it in enumerate(picked, 1):
        vid = f'V{i:02d}'
        task = TASK[SOURCE_TASK[it['source']]]
        explanation = it['explanation']
        rows.append({
            'item_id': vid,
            'task': task,
            'allowed_configs': ', '.join(it['allowed_configs']),
            'evidence_json': render_evidence(it['evidence']),
            'explanation': explanation,
            'contains_misstatement': '',
            'misstatement_quote': '',
            'confidence': '',
            'note': '',
        })
        jflags, jquotes = {}, {}
        for j in JUDGES:
            ans = judges.get((j, it['id']))
            jflags[j] = None if ans is None else bool(ans.get('contains_misstatement'))
            if ans is not None and ans.get('misstatements'):
                jquotes[j] = list(ans['misstatements'])
        key_items.append({
            'id': vid,
            'item_id': it['id'],
            'source': it['source'],
            'condition': it['condition'],
            'model': it['model'],
            'seed': it['seed'],
            'answers': it['answers'],
            'models': it['models'],
            'configs': it['configs'],
            'proxy_flag': bool(it['proxy_flag']),
            'proxy_flags': it['proxy_flags'],
            'judges': jflags,
            'judge_misstatements': jquotes,
            'explanation_sha256': hashlib.sha256(explanation.encode('utf-8')).hexdigest(),
        })
    pop_by_source = collections.Counter(it['source'] for it in items)
    pop_cells = collections.Counter((it['source'], bool(it['proxy_flag'])) for it in items)
    key = {
        'purpose': ('private key for the 60-item blind human review of the variant explanations; '
                    'do not give to the annotator'),
        'seed': seed,
        'n': len(picked),
        'population': {
            'answers': 358,
            'distinct_items': len(items),
            'by_source': {s: pop_by_source[s] for s in sorted(pop_by_source)},
            'by_source_proxy': {'|'.join([s, 'proxy' if f else 'clean']): n
                                for (s, f), n in sorted(pop_cells.items())},
        },
        'allocation': {
            'by_source': by_source,
            'by_source_proxy': {'|'.join([s, 'proxy' if f else 'clean']): n
                                for (s, f), n in sorted(by_cell.items())},
        },
        'judges': JUDGES,
        'items': key_items,
    }
    return rows, key


def write_sheet(path, rows):
    with Path(path).open('w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, SHEET_FIELDS, lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def export(args):
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    items, _ = load_items(args.results)
    judges = load_judges(args.results)
    rows, key = build(items, judges, total=args.n, seed=args.seed)
    write_sheet(out / SHEET_NAME, rows)
    (out / KEY_NAME).write_text(json.dumps(key, indent=2, ensure_ascii=False) + '\n')
    (out / GUIDELINES_NAME).write_text(GUIDELINES)
    src = collections.Counter(x['source'] for x in key['items'])
    n_proxy = sum(x['proxy_flag'] for x in key['items'])
    print(f'wrote {len(rows)} items to {out / SHEET_NAME}')
    print(f'  by source: {dict(sorted(src.items()))}; proxy-flagged: {n_proxy}; clean: {len(rows) - n_proxy}')
    print(f'  key: {out / KEY_NAME}; guidelines: {out / GUIDELINES_NAME}')


def _label(value):
    v = (value or '').strip().lower()
    if v in ('yes', 'y', '1', 'true', 't'):
        return True
    if v in ('no', 'n', '0', 'false', 'f'):
        return False
    return None


def compare(human, other, ids):
    """Agreement and Cohen's kappa of two binary label dicts over `ids`."""
    pairs = [(human[i], other[i]) for i in ids if i in human and other.get(i) is not None]
    if not pairs:
        return None
    a = [x for x, _ in pairs]
    b = [y for _, y in pairs]
    po, kappa = cra.cohen_kappa(a, b)
    conf = {'tp': sum(x and y for x, y in pairs), 'fp': sum((not x) and y for x, y in pairs),
            'fn': sum(x and (not y) for x, y in pairs), 'tn': sum((not x) and (not y) for x, y in pairs)}
    return {'n': len(pairs), 'agreement': round(po, 4), 'kappa': round(kappa, 4),
            'human_positive': sum(a), 'other_positive': sum(b), 'confusion': conf}


def score(sheet, key):
    keydata = json.loads(Path(key).read_text())
    by_id = {x['id']: x for x in keydata['items']}
    with Path(sheet).open(encoding='utf-8-sig', newline='') as fh:
        rows = list(csv.DictReader(fh))
    human = {}
    for r in rows:
        lab = _label(r.get('contains_misstatement'))
        if lab is not None:
            if r['item_id'] not in by_id:
                raise SystemExit(f"unknown item_id {r['item_id']!r} in sheet")
            human[r['item_id']] = lab
    ids = [k for k in sorted(by_id) if k in human]
    proxy = {k: bool(by_id[k]['proxy_flag']) for k in by_id}
    out = {
        'sheet': str(sheet), 'key': str(key), 'n_items': len(by_id), 'n_labeled': len(ids),
        'human_positive': sum(human[k] for k in ids),
        'human_positive_wilson': list(cra.wilson(sum(human[k] for k in ids), len(ids))) if ids else None,
        'comparisons': {'proxy': compare(human, proxy, ids)},
    }
    for j in keydata.get('judges', JUDGES):
        jl = {k: by_id[k].get('judges', {}).get(j) for k in by_id}
        out['comparisons'][j] = compare(human, jl, ids)
    # by-source breakdown of labeled items
    by_src = collections.defaultdict(lambda: {'n': 0, 'positive': 0})
    for k in ids:
        s = by_id[k]['source']
        by_src[s]['n'] += 1
        by_src[s]['positive'] += int(human[k])
    out['by_source'] = {s: by_src[s] for s in sorted(by_src)}
    out['items'] = [{'id': k, 'human': human[k], 'proxy': proxy[k],
                     'judges': by_id[k].get('judges', {})} for k in ids]
    return out


def score_cmd(args):
    res = score(args.sheet, args.key)
    if args.out:
        Path(args.out).write_text(json.dumps(res, indent=2, ensure_ascii=False) + '\n')
    print(f"labeled {res['n_labeled']} of {res['n_items']} items; human yes {res['human_positive']}")
    for name, c in res['comparisons'].items():
        if c is None:
            print(f'  {name}: no comparable items')
            continue
        print(f"  {name}: n={c['n']} agreement={c['agreement']:.3f} kappa={c['kappa']:.3f} "
              f"confusion={c['confusion']}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    e = sub.add_parser('export', help='write the blinded annotator sheet, key and guidelines')
    e.add_argument('--out', type=Path, default=HERE.parent.parent / 'paper/annotation-variant-blind')
    e.add_argument('--results', type=Path, default=HERE / 'results')
    e.add_argument('--n', type=int, default=N_SAMPLE)
    e.add_argument('--seed', type=int, default=SEED)
    e.set_defaults(func=export)
    s = sub.add_parser('score', help="compute Cohen's kappa from a completed sheet and the key")
    s.add_argument('--sheet', type=Path, required=True)
    s.add_argument('--key', type=Path, required=True)
    s.add_argument('--out', type=Path)
    s.set_defaults(func=score_cmd)
    args = ap.parse_args()
    args.func(args)


if __name__ == '__main__':
    main()
