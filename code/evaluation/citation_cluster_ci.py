"""Model-cluster bootstrap for the two headline citation shares (R21).

The paper quotes exact binomial p values for the chosen-configuration share
(252/260) and the first-half share (209/260). Those binomials treat citations
within one answer (five or six per answer) as independent. This audit adds a
dependence-aware check from the committed records only (no new model call):
it resamples the ten models with replacement (20,000 draws, fixed seed) and
reports the percentile 95% interval of each pooled share.

Usage:  python3 citation_cluster_ci.py [--check]
"""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

RES = Path(__file__).resolve().parent / 'results'
OUT = RES / 'citation-cluster-ci'

MODELS = ['qwen2.5-7b', 'llama3.1-8b', 'qwen2.5-14b', 'phi-4',
          'api-llama3.3-70b', 'api-qwen3-235b', 'api-deepseek-v3.2',
          'api-nemotron3-ultra-550b', 'api-gemini-3.8-flash', 'api-gemini-3.1-pro']
REPS = 20000
SEED = 20261228
FIRST_HALF_BLOCKS = 5  # blocks 0--4 (the first five of ten retrieval blocks)


def per_model(res: Path = RES):
    rows = {}
    for slug in MODELS:
        recs = json.loads((res / f'model-audit-{slug}' / 'records.json').read_text())
        ret = chosen = first = 0
        for r in recs:
            if r.get('variant') != 'full' or r.get('status') != 'valid':
                continue
            ans = r.get('answer') or {}
            cfg = ans.get('config')
            for cid in ans.get('cited_ids', []):
                if not cid.startswith('retrieval-'):
                    continue
                parts = cid.split('-')
                block = int(parts[2])
                ret += 1
                if cid.endswith('-' + str(cfg)):
                    chosen += 1
                if block < FIRST_HALF_BLOCKS:
                    first += 1
        rows[slug] = {'retrieval': ret, 'chosen': chosen, 'first_half': first}
    return rows


def bootstrap(rows, key):
    rng = random.Random(SEED)
    models = list(MODELS)
    stats = []
    for _ in range(REPS):
        pick = [rng.choice(models) for _ in models]
        num = sum(rows[m][key] for m in pick)
        den = sum(rows[m]['retrieval'] for m in pick)
        stats.append(num / den)
    stats.sort()
    lo = stats[int(0.025 * REPS)]
    hi = stats[int(0.975 * REPS) - 1]
    num = sum(rows[m][key] for m in MODELS)
    den = sum(rows[m]['retrieval'] for m in MODELS)
    return {'numer': num, 'denom': den, 'share': num / den,
            'ci95': [lo, hi], 'reps': REPS, 'seed': SEED}


def compute():
    rows = per_model()
    return {
        'provenance': {'source': 'committed model-audit records (full context, valid)',
                       'cluster': 'model (10 clusters); percentile bootstrap over models',
                       'reps': REPS, 'seed': SEED, 'first_half_blocks': FIRST_HALF_BLOCKS},
        'per_model': rows,
        'chosen_configuration': bootstrap(rows, 'chosen'),
        'first_half': bootstrap(rows, 'first_half'),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()
    s = compute()
    if args.check:
        saved = json.loads((OUT / 'summary.json').read_text())
        if saved != s:
            print('citation-cluster-ci summary is stale; rerun without --check')
            return 1
        print('citation-cluster-ci OK')
        return 0
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'summary.json').write_text(json.dumps(s, indent=1) + '\n')
    for k in ('chosen_configuration', 'first_half'):
        v = s[k]
        print(f"{k}: {v['numer']}/{v['denom']} = {100*v['share']:.2f}% "
              f"cluster bootstrap 95% CI [{100*v['ci95'][0]:.2f}, {100*v['ci95'][1]:.2f}]")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
