#!/usr/bin/env python3
"""Cited-subset sufficiency of the 77 full-context claims (no new labels).

The paper reports that citations are schema-valid yet one-sided: 252 of 260
cited retrieval runs belong to the chosen configuration.  This script asks a
claim-level question that the committed records can answer without any new
annotation: when a full-context claim compares configurations (or states a
rival configuration's values), does the answer's cited set contain at least
one retrieval run of every configuration the claim compares?

Inputs (committed only):
  * results/model-audit-summary/claim-audit.json  -- the 77 full-context claims
    (AI-drafted, single-author-verified labels; identical to Table 3);
  * results/model-audit-<model>/records.json      -- the five full-variant
    answers per model, each with its ``answer.cited_ids`` and ``answer.config``.

Classification (deterministic text rules, no judgement per claim):
  * ``table``  -- the claim names the training table or training mean;
  * ``cross``  -- otherwise, the claim names a configuration other than the
    answer's chosen one or a cross-configuration comparison
    ("lowest", "other config...", "versus", "all four configurations",
    "any other", "than any", "higher");
  * ``own``    -- otherwise (values of the chosen configuration only).

For a ``cross`` claim the compared set is every rival configuration the claim
names; a superlative or an "other configurations" phrase compares against all
three rivals.  A seed is *sufficient* for the claim when its cited retrieval
runs include at least one run of every compared configuration.

Output: results/model-audit-summary/cited-subset-support.json

    python3 cited_subset_support.py evaluate --out results/model-audit-summary
"""
import argparse
import collections
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = HERE / 'results'

CFG = ('s50000_aall', 's50000_aone', 's1000000_aall', 's1000000_aone')
MODEL_DIRS = {
    'Qwen2.5-7B': 'model-audit-qwen2.5-7b',
    'Llama-3.1-8B': 'model-audit-llama3.1-8b',
    'Qwen2.5-14B': 'model-audit-qwen2.5-14b',
    'Phi-4': 'model-audit-phi-4',
    'Llama-3.3-70B': 'model-audit-api-llama3.3-70b',
    'Qwen3-235B': 'model-audit-api-qwen3-235b',
    'DeepSeek-V3.2': 'model-audit-api-deepseek-v3.2',
    'Nemotron-3-Ultra-550B': 'model-audit-api-nemotron3-ultra-550b',
    'Gemini-3.8-Flash': 'model-audit-api-gemini-3.8-flash',
    'Gemini-3.1-Pro': 'model-audit-api-gemini-3.1-pro',
}
ALL_RIVALS = re.compile(
    r'lowest|other config|versus|all four config|any other')
BARE_S1000000 = re.compile(r's1000000(?!_)')


def classify(claim, chosen):
    t = claim.lower()
    if 'training table' in t or 'training mean' in t:
        return 'table'
    rivals = [c for c in CFG if c != chosen]
    if any(r in t for r in rivals):
        return 'cross'
    if BARE_S1000000.search(t) and not chosen.startswith('s1000000'):
        return 'cross'
    if ALL_RIVALS.search(t):
        return 'cross'
    return 'own'


def compared_configs(claim, chosen):
    """Rival configurations a cross claim compares the chosen one with."""
    t = claim.lower()
    rivals = [c for c in CFG if c != chosen]
    vs = set()
    for c in rivals:
        if c in t:
            vs.add(c)
    if 's1000000' in t and not ('s1000000_aall' in t or 's1000000_aone' in t):
        vs.update(c for c in rivals if c.startswith('s1000000'))
    if ALL_RIVALS.search(t):
        vs.update(rivals)
    return sorted(vs)


def run_cfg(cid):
    # retrieval-3-0-s50000_aall -> s50000_aall
    return cid.split('-', 3)[3]


def evaluate():
    audit = json.loads(
        (RES / 'model-audit-summary' / 'claim-audit.json').read_text())
    claims = [r for r in audit['claims'] if r.get('variant') == 'full']
    answers = {}
    for model, d in MODEL_DIRS.items():
        recs = json.loads((RES / d / 'records.json').read_text())
        answers[model] = [
            r['answer'] for r in recs
            if r.get('variant') == 'full' and isinstance(r.get('answer'), dict)]

    per_model = collections.OrderedDict()
    for model in MODEL_DIRS:
        az = answers[model]
        chosen = az[0]['config']
        assert all(a['config'] == chosen for a in az), model
        per_model[model] = {
            'chosen': chosen,
            'answers': len(az),
            'seeds_citing_rival_run': sum(
                1 for a in az
                if any(c.startswith('retrieval') and run_cfg(c) != chosen
                       for c in a['cited_ids'])),
            'seeds_citing_table': sum(
                1 for a in az if 'training-table' in a['cited_ids']),
            'rival_configs_cited': sorted({
                run_cfg(c) for a in az for c in a['cited_ids']
                if c.startswith('retrieval') and run_cfg(c) != chosen}),
            'seeds_citing_chosen_run': sum(
                1 for a in az
                if any(c.startswith('retrieval') and run_cfg(c) == chosen
                       for c in a['cited_ids'])),
        }

    by_class = collections.Counter()
    detail = []
    for r in claims:
        model = r['model']
        chosen = per_model[model]['chosen']
        cls = classify(r['claim'], chosen)
        by_class[cls] += 1
        az = answers[model]
        rec = {'model': model, 'claim': r['claim'], 'verdict': r['verdict'],
               'class': cls}
        if cls == 'cross':
            need = compared_configs(r['claim'], chosen)
            assert need, r['claim']
            suff = 0
            any_rival = 0
            for a in az:
                cited_cfg = {run_cfg(c) for c in a['cited_ids']
                             if c.startswith('retrieval')}
                if cited_cfg & set(need):
                    any_rival += 1
                if set(need) <= cited_cfg:
                    suff += 1
            rec.update(compared=need, seeds_sufficient=suff,
                       seeds_citing_any_compared=any_rival)
        elif cls == 'table':
            rec['seeds_citing_table'] = sum(
                1 for a in az if 'training-table' in a['cited_ids'])
        detail.append(rec)

    cross = [d for d in detail if d['class'] == 'cross']
    table = [d for d in detail if d['class'] == 'table']
    own = [d for d in detail if d['class'] == 'own']

    summary = {
        'source': 'model-audit-summary/claim-audit.json + ten model-audit-*/records.json (variant=full)',
        'n_full_context_claims': len(claims),
        'classes': dict(by_class),
        'answers': {
            'total': sum(v['answers'] for v in per_model.values()),
            'citing_chosen_run': sum(
                v['seeds_citing_chosen_run'] for v in per_model.values()),
            'citing_rival_run': sum(
                v['seeds_citing_rival_run'] for v in per_model.values()),
        },
        'cross': {
            'n_claims': len(cross),
            'n_never_sufficient': sum(
                1 for c in cross if c['seeds_sufficient'] == 0),
            'n_sufficient_in_any_seed': sum(
                1 for c in cross if c['seeds_sufficient'] > 0),
            'n_citing_any_compared_config': sum(
                1 for c in cross if c['seeds_citing_any_compared'] > 0),
            'n_claims_in_models_citing_no_rival_run': sum(
                1 for c in cross
                if per_model[c['model']]['seeds_citing_rival_run'] == 0),
        },
        'table': {
            'n_claims': len(table),
            'n_all_seeds_cite_table': sum(
                1 for c in table if c['seeds_citing_table'] == 5),
            'n_no_seed_cites_table': sum(
                1 for c in table if c['seeds_citing_table'] == 0),
            'claims_without_table_citation': [
                {'model': c['model'], 'claim': c['claim'],
                 'verdict': c['verdict']}
                for c in table if c['seeds_citing_table'] < 5],
        },
        'own': {
            'n_claims': len(own),
            'n_in_models_citing_chosen_run_all_seeds': sum(
                1 for c in own
                if per_model[c['model']]['seeds_citing_chosen_run'] == 5),
        },
        'per_model': per_model,
        'claims': detail,
    }
    return summary


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    ev = sub.add_parser('evaluate')
    ev.add_argument('--out', default='results/model-audit-summary')
    args = ap.parse_args()
    s = evaluate()
    out = RES / 'model-audit-summary' / 'cited-subset-support.json' \
        if args.out == 'results/model-audit-summary' \
        else Path(args.out) / 'cited-subset-support.json'
    out.write_text(json.dumps(s, indent=1, ensure_ascii=False) + '\n')
    print('claims:', s['n_full_context_claims'], s['classes'])
    print('answers:', s['answers'])
    print('cross:', s['cross'])
    print('table:', {k: v for k, v in s['table'].items()
                     if k != 'claims_without_table_citation'})
    print('own:', s['own'])
    print('wrote', out)


if __name__ == '__main__':
    main()
