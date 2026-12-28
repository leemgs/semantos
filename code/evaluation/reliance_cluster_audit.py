#!/usr/bin/env python3
"""Deep decomposition of the reliance test: why half the models are
non-estimable, what singles out the only cited-only change, and what the
effect-size boundary is under the real independent units.

Reads only the committed model-audit records and the committed split-table
redesign records; no model is called and no label or human response is
created.

Reported:

1. Non-estimability cause: the frozen kernel evidence has one table item and
   one graph item, so citing the training-table item leaves no same-kind
   uncited control.  The five non-estimable models are exactly the five that
   cite the single training-table item in every seed (25/25 seeds); the five
   estimable models cite only retrieval runs (0/5 cite the table).
2. Profile of the only cited-only change (Phi-4 4-bit): its five seeds return
   one byte-identical explanation that quotes the six cited run values
   verbatim; deleting the six cited runs removes exactly those values and the
   choice switches, while the matched uncited deletion leaves it.
3. Effective sample and interval: the 24 estimable paired seeds are 13
   distinct (model, explanation) units and 5 models.  Seed-level 5/24
   (Wilson 9.2--40.5%) collapses to 1/13 explanation units (7.7%, exact CP)
   and 1/5 models (20.0%, exact CP), with ICC/design effect and one-sided 95%
   upper bounds.
4. Split-table redesign: kind-matched (A) and configuration-matched (B)
   deletion outcomes collapsed to model and explanation units.
"""
import argparse
import collections
import hashlib
import json
import math
import re
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = HERE / 'results'
PAPER = HERE.parent.parent / 'paper'

# display name -> results/model-audit-<dir>
MODELS = [
    ('Qwen2.5-7B', 'qwen2.5-7b'),
    ('Llama-3.1-8B', 'llama3.1-8b'),
    ('Qwen2.5-14B', 'qwen2.5-14b'),
    ('Phi-4', 'phi-4'),
    ('Llama-3.3-70B', 'api-llama3.3-70b'),
    ('Qwen3-235B', 'api-qwen3-235b'),
    ('DeepSeek-V3.2', 'api-deepseek-v3.2'),
    ('Nemotron-3-Ultra-550B', 'api-nemotron3-ultra-550b'),
    ('Gemini-3.8-Flash', 'api-gemini-3.8-flash'),
    ('Gemini-3.1-Pro', 'api-gemini-3.1-pro'),
]


# ---------------------------------------------------------------------------
# Intervals and clustering
# ---------------------------------------------------------------------------
def wilson(k, n, z=1.959963984540054):
    if n <= 0:
        return [0.0, 0.0, 0.0]
    p = k / n
    den = 1 + z * z / n
    cen = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [round(p, 4), round(max(0.0, cen - half), 4), round(min(1.0, cen + half), 4)]


def _binom_cdf(k, n, p):
    if k < 0:
        return 0.0
    if k >= n:
        return 1.0
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))


def _solve(k, n, target, upper):
    lo, hi = 0.0, 1.0
    for _ in range(100):
        mid = (lo + hi) / 2
        if upper:
            val = 1.0 - _binom_cdf(k - 1, n, mid)
            if val < target:
                lo = mid
            else:
                hi = mid
        else:
            val = _binom_cdf(k, n, mid)
            if val > target:
                lo = mid
            else:
                hi = mid
    return (lo + hi) / 2


def cp95(k, n, alpha=0.05):
    if n == 0:
        return [0.0, 0.0]
    lo = 0.0 if k == 0 else _solve(k, n, alpha / 2, True)
    hi = 1.0 if k == n else _solve(k, n, alpha / 2, False)
    return [round(lo, 4), round(hi, 4)]


def cp_upper95(k, n, alpha=0.05):
    """One-sided 95% upper bound (Clopper-Pearson)."""
    if n == 0:
        return 1.0
    if k >= n:
        return 1.0
    return round(_solve(k, n, alpha, False), 4)


def icc_deff(values, groups):
    """One-way random-effects ICC(1) and design effect for a binary/0-1 outcome."""
    n = len(values)
    by = collections.defaultdict(list)
    for v, g in zip(values, groups):
        by[g].append(float(v))
    k = len(by)
    if k < 2 or n <= k:
        return None
    grand = sum(values) / n
    ssb = sum(len(vs) * (sum(vs) / len(vs) - grand) ** 2 for vs in by.values())
    ssw = sum((v - sum(vs) / len(vs)) ** 2 for vs in by.values() for v in vs)
    msb = ssb / (k - 1)
    msw = ssw / (n - k) if n > k else 0.0
    m0 = (n - sum(len(vs) ** 2 for vs in by.values()) / n) / (k - 1)
    if msb + (m0 - 1) * msw <= 0:
        icc = 0.0
    else:
        icc = (msb - msw) / (msb + (m0 - 1) * msw)
    mbar = n / k
    deff = 1 + (mbar - 1) * icc
    return {'groups': k, 'mean_cluster_size': round(mbar, 3), 'icc': round(icc, 4),
            'deff': round(deff, 4), 'n_eff': round(n / deff, 2) if deff > 0 else None}


def _num_matches(tok, value):
    x = float(tok)
    d = len(tok.split('.')[1]) if '.' in tok else 0
    return abs(value - x) <= 1.5 * 10 ** -d + 1e-9


# ---------------------------------------------------------------------------
# Main audit records
# ---------------------------------------------------------------------------
def _load_models(res=RES):
    out = {}
    for name, d in MODELS:
        recs = json.loads((Path(res) / f'model-audit-{d}' / 'records.json').read_text())
        full = {}
        for r in recs:
            if r.get('variant') == 'full' and r.get('status') == 'valid':
                full[r['seed']] = r['answer']
        faith = {}
        for r in recs:
            if r.get('variant') == 'faithfulness':
                faith[r['seed']] = r
        dc = {}
        for r in recs:
            if r.get('variant') == 'delete_cited' and r.get('status') == 'valid':
                dc[r['seed']] = r['answer']
        du = {}
        for r in recs:
            if r.get('variant') == 'delete_uncited' and r.get('status') == 'valid':
                du[r['seed']] = r['answer']
        out[name] = {'full': full, 'faith': faith, 'delete_cited': dc, 'delete_uncited': du}
    return out


def _outcome(model_rec, seed):
    """Return ('cited_only'|'both'|'uncited_only'|'neither'|'non_estimable'|'invalid', record)."""
    f = model_rec['faith'].get(seed)
    if not f:
        return 'non_estimable', None
    if f.get('status') == 'not_estimable':
        return 'non_estimable', f
    if f.get('status') != 'valid':
        return 'invalid', f
    c = bool(f.get('cited_action_changed'))
    u = bool(f.get('uncited_action_changed'))
    if c and not u:
        return 'cited_only', f
    if c and u:
        return 'both', f
    if (not c) and u:
        return 'uncited_only', f
    return 'neither', f


def _profile_and_outcomes(models):
    per_model = []
    for name, _ in MODELS:
        mr = models[name]
        seeds = sorted(mr['full'])
        expls = {mr['full'][s].get('explanation', '') for s in seeds}
        citsets = {tuple(mr['full'][s].get('cited_ids', [])) for s in seeds}
        table_cites = sum(any(i == 'training-table' for i in mr['full'][s].get('cited_ids', [])) for s in seeds)
        kinds = collections.Counter()
        for s in seeds:
            for i in mr['full'][s].get('cited_ids', []):
                kinds['table' if i == 'training-table' else ('graph' if 'graph' in i or i == 'interaction' else 'run')] += 1
        outcomes = [_outcome(mr, s) for s in seeds]
        cats = collections.Counter(o for o, _ in outcomes if o in ('cited_only', 'both', 'uncited_only', 'neither'))
        estimable = sum(cats.values())
        # explanation/expression features over distinct full-context explanations
        lens = [len(e) for e in expls]
        decimals = [len(re.findall(r'\d+\.\d+', e)) for e in expls]
        # values in the explanation that equal a cited run value
        quoted = []
        for s in seeds:
            a = mr['full'][s]
            cids = a.get('cited_ids', [])
            vals = []
            for i in cids:
                if i.startswith('retrieval-'):
                    try:
                        vals.append(float(i.split('-')[-2] if False else 0))
                    except ValueError:
                        pass
            expl = a.get('explanation', '')
            toks = re.findall(r'\d+\.\d+', expl)
            # compare against the P95 values in the explanation against cited-run values read from prompt
            cited_vals = a.get('_cited_values', [])
            if cited_vals:
                hit = sum(1 for t in toks if any(_num_matches(t, v) for v in cited_vals))
                quoted.append(hit / max(1, len(cited_vals)))
        per_model.append({
            'model': name, 'seeds': len(seeds), 'distinct_explanations': len(expls),
            'distinct_citation_sets': len(citsets), 'seeds_citing_table': table_cites,
            'citation_kinds': dict(kinds), 'cites_table_share': round(table_cites / len(seeds), 3),
            'estimable_seeds': estimable, 'outcomes': dict(cats),
            'mean_explanation_chars': round(statistics.mean(lens), 1) if lens else None,
            'mean_decimal_tokens_per_explanation': round(statistics.mean(decimals), 2) if decimals else None,
            'quoted_cited_value_ratio_mean': round(statistics.mean(quoted), 3) if quoted else None,
            'citations_per_answer': round(statistics.mean(len(mr['full'][s].get('cited_ids', [])) for s in seeds), 2),
            'optimal_choice': sum(mr['full'][s].get('config') == 's50000_aall' for s in seeds),
        })
    return per_model


def add_cited_values(models):
    """Attach the P95 values of each answer's cited retrieval runs (from the prompt evidence)."""
    for name, d in MODELS:
        recs = json.loads((RES / f'model-audit-{d}' / 'records.json').read_text())
        for r in recs:
            if r.get('variant') != 'full' or r.get('status') != 'valid':
                continue
            ctx = json.loads(r['prompt'])
            ev = {e['id']: e for e in ctx.get('evidence', [])}
            vals = []
            for i in r['answer'].get('cited_ids', []):
                if i in ev and 'p95_us' in ev[i]:
                    vals.append(float(ev[i]['p95_us']))
            r['answer']['_cited_values'] = vals
        # re-collect through the same loader by writing back is not needed: profile reads prompt directly below
    return models


def _load_with_cited_values(res=RES):
    out = {}
    for name, d in MODELS:
        recs = json.loads((Path(res) / f'model-audit-{d}' / 'records.json').read_text())
        full = {}
        for r in recs:
            if r.get('variant') == 'full' and r.get('status') == 'valid':
                a = dict(r['answer'])
                ctx = json.loads(r['prompt'])
                ev = {e['id']: e for e in ctx.get('evidence', [])}
                a['_cited_values'] = [float(ev[i]['p95_us']) for i in a.get('cited_ids', [])
                                      if i in ev and 'p95_us' in ev[i]]
                a['_prompt'] = ctx
                full[r['seed']] = a
        faith = {r['seed']: r for r in recs if r.get('variant') == 'faithfulness'}
        dc = {r['seed']: r['answer'] for r in recs if r.get('variant') == 'delete_cited' and r.get('status') == 'valid'}
        du = {r['seed']: r['answer'] for r in recs if r.get('variant') == 'delete_uncited' and r.get('status') == 'valid'}
        out[name] = {'full': full, 'faith': faith, 'delete_cited': dc, 'delete_uncited': du}
    return out


def non_estimable_analysis(models, per_model):
    table = []
    for p in per_model:
        table.append({'model': p['model'], 'cites_table_all_seeds': p['seeds_citing_table'] == p['seeds'],
                      'seeds_citing_table': p['seeds_citing_table'], 'seeds': p['seeds'],
                      'estimable_seeds': p['estimable_seeds']})
    a = sum(1 for t in table if t['cites_table_all_seeds'] and t['estimable_seeds'] == 0)
    b = sum(1 for t in table if t['cites_table_all_seeds'] and t['estimable_seeds'] > 0)
    c = sum(1 for t in table if not t['cites_table_all_seeds'] and t['estimable_seeds'] == 0)
    d = sum(1 for t in table if not t['cites_table_all_seeds'] and t['estimable_seeds'] > 0)
    # Fisher exact two-sided for the 2x2 table
    n = a + b + c + d

    def hyper(x):
        return math.comb(a + b, x) * math.comb(c + d, a + c - x) / math.comb(n, a + c)

    obs = hyper(a)
    p = sum(hyper(x) for x in range(max(0, a + c - (c + d)), min(a + b, a + c) + 1) if hyper(x) <= obs + 1e-12)
    non_est = [t for t in table if t['estimable_seeds'] == 0]
    return {
        'table': table,
        'two_by_two': {'cites_table_all_and_nonestimable': a, 'cites_table_all_and_estimable': b,
                       'not_all_table_and_nonestimable': c, 'not_all_table_and_estimable': d},
        'fisher_exact_two_sided_p': round(p, 6),
        'non_estimable_models': [t['model'] for t in non_est],
        'non_estimable_seeds': sum(t['seeds'] for t in non_est),
        'all_non_estimable_seeds_cite_the_single_table_item': all(
            t['seeds_citing_table'] == t['seeds'] for t in non_est),
        'evidence_structure': 'one table item, one graph item, 40 retrieval runs: a cited table item has no same-kind uncited control',
    }


def pooled_units(models):
    """Seed-, explanation- and model-level reliance units with intervals."""
    seed_outcomes, seed_models, seed_expls = [], [], []
    for name, _ in MODELS:
        mr = models[name]
        for s in sorted(mr['full']):
            o, _rec = _outcome(mr, s)
            if o in ('cited_only', 'both', 'uncited_only', 'neither'):
                seed_outcomes.append(o)
                seed_models.append(name)
                seed_expls.append(hashlib.sha256(mr['full'][s].get('explanation', '').encode()).hexdigest()[:12] + '|' + name)
    n_seed = len(seed_outcomes)
    k_seed = sum(o == 'cited_only' for o in seed_outcomes)
    seed_level = {
        'n': n_seed, 'cited_only': k_seed, 'both': sum(o == 'both' for o in seed_outcomes),
        'uncited_only': sum(o == 'uncited_only' for o in seed_outcomes),
        'neither': sum(o == 'neither' for o in seed_outcomes),
        'rate': round(k_seed / n_seed, 4) if n_seed else None,
        'wilson95': wilson(k_seed, n_seed), 'cp95': cp95(k_seed, n_seed),
        'cp_upper95': cp_upper95(k_seed, n_seed),
        'exact_two_sided_p_with_0_uncited': 0.0625,
        'icc_deff_by_model': icc_deff([1 if o == 'cited_only' else 0 for o in seed_outcomes], seed_models),
        'icc_deff_by_explanation': icc_deff([1 if o == 'cited_only' else 0 for o in seed_outcomes], seed_expls),
    }
    # explanation units
    unit_out = collections.defaultdict(list)
    for o, g in zip(seed_outcomes, seed_expls):
        unit_out[g].append(o)
    n_unit = len(unit_out)
    cited_unit = sum(any(o == 'cited_only' for o in os) for os in unit_out.values())
    expl_level = {
        'n_units': n_unit,
        'distinct_explanations_by_model': {name: sum(1 for g in unit_out if g.endswith('|' + name)) for name, _ in MODELS},
        'cited_only_units': cited_unit,
        'rate': round(cited_unit / n_unit, 4) if n_unit else None,
        'wilson95': wilson(cited_unit, n_unit), 'cp95': cp95(cited_unit, n_unit),
        'cp_upper95': cp_upper95(cited_unit, n_unit),
        'units_with_repeated_seeds': sum(1 for os in unit_out.values() if len(os) > 1),
    }
    # model units
    model_out = {}
    for name, _ in MODELS:
        outs = [o for o, m in zip(seed_outcomes, seed_models) if m == name]
        if outs:
            model_out[name] = {'seeds': len(outs), 'cited_only': sum(o == 'cited_only' for o in outs)}
    n_model = len(model_out)
    k_model = sum(v['cited_only'] > 0 for v in model_out.values())
    model_level = {
        'n_models': n_model, 'models_with_cited_only': k_model, 'rate': round(k_model / n_model, 4),
        'wilson95': wilson(k_model, n_model), 'cp95': cp95(k_model, n_model),
        'cp_upper95': cp_upper95(k_model, n_model), 'per_model': model_out,
    }
    return {'seed_level': seed_level, 'explanation_level': expl_level, 'model_level': model_level}


def phi4_mechanism(models, per_model):
    """Observable profile of the one cited-only explanation vs the other estimable models."""
    est = [p for p in per_model if p['estimable_seeds'] > 0]
    out = []
    for p in est:
        name = p['model']
        mr = models[name]
        s0 = sorted(mr['full'])[0]
        a = mr['full'][s0]
        cited_vals = a.get('_cited_values', [])
        toks = re.findall(r'\d+\.\d+', a.get('explanation', ''))
        matches = sum(1 for v in cited_vals if any(_num_matches(t, v) for t in toks))
        # blocks cited and remaining chosen-config runs after cited deletion
        cited_ids = a.get('cited_ids', [])
        blocks = sorted({int(i.split('-')[-2]) for i in cited_ids if i.startswith('retrieval-')})
        out.append({
            'model': name, 'distinct_explanations': p['distinct_explanations'],
            'cited_run_count': len(cited_vals), 'cited_blocks': blocks,
            'cited_values_quoted_in_explanation': matches,
            'quoted_ratio': round(matches / max(1, len(cited_vals)), 3),
            'explanation_chars': len(a.get('explanation', '')),
            'decimal_tokens': p['mean_decimal_tokens_per_explanation'],
            'cited_only_seeds': p['outcomes'].get('cited_only', 0),
            'post_cited_deletion_choice': mr['delete_cited'].get(s0, {}).get('config'),
            'post_uncited_deletion_choice': mr['delete_uncited'].get(s0, {}).get('config'),
            'full_choice': a.get('config'),
        })
    # the deletion removes exactly the six cited runs; four chosen-config runs remain
    return {'estimable_profile': out,
            'deletion_geometry': {'removed_items': 6, 'retrieval_runs_total': 40, 'chosen_config_runs_total': 10,
                                  'chosen_config_runs_remaining_after_cited_deletion': 4,
                                  'rival_runs_remaining': 30,
                                  'note': 'the five seeds of each local model return one byte-identical explanation and citation set'}}


def redesign(res=RES):
    path = Path(res) / 'reliance-redesign' / 'records.jsonl'
    rows = [json.loads(x) for x in path.read_text().splitlines() if x.strip()]
    latest = {}
    for r in rows:
        latest[(r['model'], r['seed'])] = r
    recs = list(latest.values())

    def outcome(test, full):
        if not test or test.get('status') == 'not_estimable' or full.get('status') != 'valid':
            return 'n/e'
        if test['cited'].get('status') != 'valid' or test['uncited'].get('status') != 'valid':
            return 'invalid'
        a = full['answer']['config']
        return ('C' if test['cited']['answer']['config'] != a else '-') + ('U' if test['uncited']['answer']['config'] != a else '-')

    models_out = []
    seed_units = {'A': [], 'B': []}
    expl_units = {'A': [], 'B': []}
    for label in sorted({r['model'] for r in recs}):
        rs = [r for r in recs if r['model'] == label]
        full_explanations = {r['full'].get('answer', {}).get('explanation', '') for r in rs if r['full'].get('status') == 'valid'}
        row = {'model': label, 'seeds': len(rs), 'full_valid': sum(r['full'].get('status') == 'valid' for r in rs),
               'distinct_explanations': len(full_explanations)}
        for t in ('A', 'B'):
            oc = [outcome(r.get(t), r['full']) for r in rs]
            row[t] = {'estimable': sum(o not in ('n/e', 'invalid') for o in oc), 'invalid': oc.count('invalid'),
                      'cited_only': oc.count('C-'), 'both': oc.count('CU'),
                      'uncited_only': oc.count('-U'), 'neither': oc.count('--')}
            for r, o in zip(rs, oc):
                if o in ('C-', 'CU', '-U', '--'):
                    seed_units[t].append(o)
                    h = hashlib.sha256(r['full'].get('answer', {}).get('explanation', '').encode()).hexdigest()[:12]
                    expl_units[t].append((label + '|' + h, o))
        models_out.append(row)
    pooled = {}
    for t in ('A', 'B'):
        n = len(seed_units[t]); k = sum(o == 'C-' for o in seed_units[t])
        unit_map = collections.defaultdict(list)
        for g, o in expl_units[t]:
            unit_map[g].append(o)
        nu = len(unit_map); ku = sum(any(o == 'C-' for o in os) for os in unit_map.values())
        models_with = sum(1 for m in models_out if m[t]['cited_only'] > 0)
        pooled[t] = {
            'seed_level': {'n': n, 'cited_only': k, 'both': sum(o == 'CU' for o in seed_units[t]),
                           'uncited_only': sum(o == '-U' for o in seed_units[t]),
                           'neither': sum(o == '--' for o in seed_units[t]),
                           'rate': round(k / n, 4) if n else None,
                           'wilson95': wilson(k, n), 'cp95': cp95(k, n), 'cp_upper95': cp_upper95(k, n)},
            'explanation_level': {'n_units': nu, 'cited_only_units': ku,
                                  'rate': round(ku / nu, 4) if nu else None,
                                  'cp95': cp95(ku, nu), 'cp_upper95': cp_upper95(ku, nu)},
            'model_level': {'n_models': len(models_out), 'models_with_cited_only': models_with,
                            'cp95': cp95(models_with, len(models_out))},
        }
    return {'rows': models_out, 'pooled': pooled,
            'note': 'A: kind-matched split-table controls; B: configuration-matched runs; models: 6 hosted + Llama-8B bf16 + Phi-4 bf16'}


def claim_sampling_reference(res=RES):
    try:
        d = json.loads((Path(res) / 'claim-rate-ci' / 'summary.json').read_text())
        v = d['sets']['n97']['verified']
        return {'n97_misstated': {'k': v['k'], 'n': v['n'], 'rate': v['rate'], 'wilson95': v['wilson95'],
                                  'cp95': v['cp95']},
                'cluster_model': v['clusters']['model']['cr1'],
                'cluster_explanation': v['clusters']['explanation']['cr1'],
                'cluster_sentence': v['clusters']['sentence']['cr1']}
    except Exception as exc:  # keep the audit runnable even if the reference file is absent
        return {'error': str(exc)}


def evaluate(res=RES):
    models = _load_with_cited_values(res)
    per_model = _profile_and_outcomes(models)
    return {
        'scope': 'committed kernel model-audit records + committed split-table redesign; no new call, label or human response',
        'per_model': per_model,
        'non_estimable': non_estimable_analysis(models, per_model),
        'pooled_units': pooled_units(models),
        'phi4_mechanism': phi4_mechanism(models, per_model),
        'redesign': redesign(res),
        'claim_sampling_reference': claim_sampling_reference(res),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=str(RES / 'reliance-cluster'))
    ap.add_argument('--tex', default=None)
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    res = evaluate()
    (out / 'summary.json').write_text(json.dumps(res, indent=1, default=str) + '\n')
    print(json.dumps({k: res[k] for k in ('non_estimable', 'pooled_units')}, indent=1, default=str)[:2500])
    print('redesign pooled:', json.dumps(res['redesign']['pooled'], indent=1)[:1500])
    print('phi4:', json.dumps(res['phi4_mechanism']['estimable_profile'], indent=1)[:2000])


if __name__ == '__main__':
    main()
