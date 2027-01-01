#!/usr/bin/env python3
"""Within-cross tiering of the quantifier--citation mismatch triage screen.

cited_subset_triage.py showed that the deterministic cited-subset class
(``cross`` = comparative claim whose cited set covers no compared
configuration set completely; 0/41 sufficient) flags 41/77 claims and
captures 28/32 misstatements.  This script asks the follow-up question raised
by a reviewer: *within* the 41 cross-configuration claims, which claims carry
the errors?  It applies one deterministic, post-hoc text rule (no new label,
call or observation) that separates

  * tier 1 -- quantified ranking/comparison claims: a cross-configuration
    claim that contains a comparative predicate ("lowest", "higher", ...) AND
    a universal, regularity or significance qualifier ("consistently",
    "across all", "all other", "any other", "significantly", "every", ...),
    e.g. "s50000_aall is consistently the lowest in retrieval runs" or
    "all other configurations exhibit significantly higher P95";
  * tier 2 -- the remaining cross-configuration claims: descriptive
    rival-value reports ("s50000_aone ranges from 85.0 to 430.7 us") and
    unquantified comparisons ("s50000_aall has the lowest average P95");
  * tier 3 -- the 36 own-value and training-table claims (non-cross).

It reports, from the committed claims and existing labelings only:
  * misstated rate per tier (verified labels, three blind non-author sheets,
    blind majority, strictest rung) with Wilson and exact Clopper-Pearson
    95% intervals;
  * the tier-1 screening operating point (sensitivity, PPV, flags per catch)
    and a three-point workload--catch curve (claims checked vs misstatements
    caught), with the random-ordering baseline and the normalized area;
  * Fisher exact tests between tiers and a Cochran-Armitage trend test;
  * model-cluster bootstrap and leave-one-model-out checks;
  * sensitivity of the tier-1 rule to six text-rule variants, and of the
    class split to five class-definition variants (all remaining subsets of
    cross claims are still 0-sufficient);
  * the same tier rule applied to the 21 unlisted statements of
    claim-boundary.json (rule verdicts, not human labels) as a consistency
    check.

The rule is exploratory and post-hoc (chosen after the class labels
existed); overstatement is by definition a quantifier outrunning the
evidence, so tier 1's precision is partly definitional.  No new label,
model call or observation is created.

Inputs (committed only):
  * results/model-audit-summary/cited-subset-support.json
  * results/model-audit-summary/claim-boundary.json
  * paper/{second,third,fourth}-annotator-labels.csv

Output: results/model-audit-summary/cited-subset-tiers.json

    python3 cited_subset_tiers.py
"""
import collections
import csv
import json
import math
import random
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
MISSTATED = {'overstated', 'wrong', 'wrong unit', 'wrong attribution'}
STRICT = {'wrong', 'wrong unit', 'wrong attribution'}

# Deterministic text rules (same vocabulary the paper reports; chosen on the
# claim texts, not on the verdicts).
RANK = re.compile(
    r'\b(lowest|highest|lower|higher|better|worse|outperform\w*|'
    r'exceed\w*|above|below|superior|inferior)\b')
QUANT = re.compile(
    r'(consistently|across all|all other|all four|any other|any s\d|'
    r'significantly|in all|every)')
QUANT_WIDE = re.compile(
    r'(consistently|across all|all other|all four|any other|any s\d|'
    r'significantly|in all|every|across|\ball\b)')
QUANT_NO_SIG = re.compile(
    r'(consistently|across all|all other|all four|any other|any s\d|'
    r'in all|every)')
CFG = ('s50000_aall', 's50000_aone', 's1000000_aall', 's1000000_aone')


def wilson(k, n):
    z = 1.959964
    if n == 0:
        return [None, None]
    ph = k / n
    den = 1 + z * z / n
    cen = (ph + z * z / (2 * n)) / den
    half = z * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / den
    return [round(max(0.0, cen - half), 4), round(min(1.0, cen + half), 4)]


def _binom_tail_ge(k, n, p):
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i)
               for i in range(k, n + 1))


def _binom_tail_le(k, n, p):
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i)
               for i in range(0, k + 1))


def clopper_pearson(k, n, alpha=0.05):
    """Exact two-sided Clopper-Pearson binomial interval."""
    if n == 0:
        return [None, None]
    if k == 0:
        lo = 0.0
    else:
        a, b = 0.0, 1.0
        for _ in range(100):
            mid = (a + b) / 2
            if _binom_tail_ge(k, n, mid) < alpha / 2:
                a = mid
            else:
                b = mid
        lo = (a + b) / 2
    if k == n:
        hi = 1.0
    else:
        a, b = 0.0, 1.0
        for _ in range(100):
            mid = (a + b) / 2
            if _binom_tail_le(k, n, mid) > alpha / 2:
                a = mid
            else:
                b = mid
        hi = (a + b) / 2
    return [round(lo, 4), round(hi, 4)]


def fisher_two_sided(a, n1, b, n2):
    """Two-sided Fisher exact p for a/n1 vs b/n2 (same hypergeometric
    convention as cited_subset_misstatement.fisher_two_sided)."""
    N = n1 + n2
    col1 = a + b
    col2 = N - col1

    def hyper(x):
        return (math.comb(col1, x) * math.comb(col2, n1 - x)
                / math.comb(N, n1))

    p_obs = hyper(a)
    lo = max(0, n1 - col2)
    hi = min(n1, col1)
    return sum(hyper(x) for x in range(lo, hi + 1)
               if hyper(x) <= p_obs * (1 + 1e-9))


def cochran_armitage(counts, totals, scores):
    """Cochran-Armitage trend test (two-sided normal approximation)."""
    N = sum(totals)
    X = sum(counts)
    pbar = X / N
    T = sum(w * (x - n * pbar) for w, x, n in zip(scores, counts, totals))
    var = pbar * (1 - pbar) * (
        sum(w * w * n for w, n in zip(scores, totals))
        - sum(w * n for w, n in zip(scores, totals)) ** 2 / N)
    z = T / math.sqrt(var)
    p = math.erfc(abs(z) / math.sqrt(2))
    return {'z': round(z, 3), 'p_two_sided': float(f'{p:.3e}'),
            'scores': scores}


def tier_of(claim, quant=QUANT, rank=RANK):
    if claim['class'] != 'cross':
        return 3
    t = claim['claim'].lower()
    return 1 if (rank.search(t) and quant.search(t)) else 2


def op(tp, fp, fn, tn):
    n = tp + fp + fn + tn
    sens = tp / (tp + fn) if tp + fn else None
    spec = tn / (tn + fp) if tn + fp else None
    return {
        'tp': tp, 'fp': fp, 'fn': fn, 'tn': tn, 'n': n,
        'flagged': tp + fp,
        'flag_share': round((tp + fp) / n, 4),
        'caught': tp,
        'catch_share': round(tp / (tp + fn), 4),
        'sensitivity': round(sens, 4),
        'sensitivity_wilson95': wilson(tp, tp + fn),
        'sensitivity_cp95': clopper_pearson(tp, tp + fn),
        'specificity': round(spec, 4),
        'specificity_wilson95': wilson(tn, tn + fp),
        'ppv': round(tp / (tp + fp), 4) if tp + fp else None,
        'ppv_cp95': clopper_pearson(tp, tp + fp) if tp + fp else None,
        'npv': round(tn / (tn + fn), 4) if tn + fn else None,
        'flags_per_catch': round((tp + fp) / tp, 3) if tp else None,
    }


def evaluate():
    data = json.loads(
        (HERE / 'results' / 'model-audit-summary'
         / 'cited-subset-support.json').read_text())
    claims = data['claims']
    assert len(claims) == 77

    annotators = {}
    for name, prefix in (('blind1', 'second'), ('blind2', 'third'),
                         ('blind3', 'fourth')):
        rows = list(csv.DictReader(
            open(REPO / 'paper' / f'{prefix}-annotator-labels.csv')))
        col = [k for k in rows[0] if k.endswith('_label')][0]
        by_key = {}
        for r in rows:
            if r['variant'] != 'full':
                continue
            key = (r['model'], r['claim'])
            if key in by_key:
                assert by_key[key] == r[col], (name, key)
            by_key[key] = r[col]
        annotators[name] = by_key

    def is_misstated(c, labeling):
        if labeling == 'verified':
            return c['verdict'] in MISSTATED
        if labeling == 'strictest':
            return c['verdict'] in STRICT
        if labeling == 'blind_majority':
            votes = sum(
                annotators[n][(c['model'], c['claim'])] in MISSTATED
                for n in annotators)
            return votes >= 2
        return annotators[labeling][(c['model'], c['claim'])] in MISSTATED

    tiers = {c['claim']: tier_of(c) for c in claims}
    by_tier = {t: [c for c in claims if tiers[c['claim']] == t]
               for t in (1, 2, 3)}
    assert [len(by_tier[t]) for t in (1, 2, 3)] == [21, 20, 36]

    # Tier table under every existing labeling.
    by_labeling = {}
    for lab in ('verified', 'blind1', 'blind2', 'blind3',
                'blind_majority', 'strictest'):
        entry = {}
        for t in (1, 2, 3):
            sub = by_tier[t]
            k = sum(is_misstated(c, lab) for c in sub)
            entry[f'tier{t}'] = {
                'n': len(sub), 'misstated': k,
                'rate': round(k / len(sub), 4),
                'rate_wilson95': wilson(k, len(sub)),
                'rate_cp95': clopper_pearson(k, len(sub)),
            }
        by_labeling[lab] = entry

    tier1_verified = by_labeling['verified']['tier1']
    assert (tier1_verified['n'], tier1_verified['misstated']) == (21, 21)

    verdicts = {f'tier{t}': dict(sorted(collections.Counter(
        c['verdict'] for c in by_tier[t]).items())) for t in (1, 2, 3)}

    # Operating points of the graded screen (verified labels).
    mis = [c for c in claims if c['verdict'] in MISSTATED]
    total_mis = len(mis)
    assert total_mis == 32

    def point(tier_set):
        flagged = [c for c in claims if tiers[c['claim']] in tier_set]
        tp = sum(c['verdict'] in MISSTATED for c in flagged)
        fp = len(flagged) - tp
        fn = total_mis - tp
        tn = len(claims) - len(flagged) - fn
        o = op(tp, fp, fn, tn)
        budget = len(flagged)
        o['budget_fraction'] = round(budget / 77, 4)
        o['random_expected_caught'] = round(total_mis * budget / 77, 2)
        o['tiers'] = list(tier_set)
        return o

    points = {
        'tier1_only': point({1}),
        'tier1_tier2': point({1, 2}),
        'all': point({1, 2, 3}),
    }
    assert (points['tier1_only']['tp'], points['tier1_only']['fp']) == (21, 0)
    assert (points['tier1_tier2']['tp'], points['tier1_tier2']['fp']) == (28, 13)
    assert (points['all']['tp'], points['all']['fn']) == (32, 0)

    # Workload--catch curve: claims are checked in tier order, random order
    # inside a tier, so the curve is piecewise linear through (0,0), the
    # cumulative tier sizes and catches.
    sizes = [21, 20, 36]
    catches = [21, 7, 4]
    curve_pts = [[0, 0]]
    cum_n = cum_k = 0
    for s, k in zip(sizes, catches):
        cum_n += s
        cum_k += k
        curve_pts.append([cum_n, cum_k])
    area = 0.0
    for k in range(1, 78):
        if k <= 21:
            caught = float(k)
        elif k <= 41:
            caught = 21 + 7 * (k - 21) / 20
        else:
            caught = 28 + 4 * (k - 41) / 36
        area += caught
    norm_area = area / (77 * 32)
    random_area = 0.5
    assert curve_pts == [[0, 0], [21, 21], [41, 28], [77, 32]]
    assert round(norm_area, 4) == 0.7332

    # Between-tier tests (verified labels, claims treated as independent).
    c1, n1 = by_labeling['verified']['tier1']['misstated'], 21
    c2, n2 = by_labeling['verified']['tier2']['misstated'], 20
    c3, n3 = by_labeling['verified']['tier3']['misstated'], 36
    tests = {
        'fisher_tier1_vs_tier2': float(f'{fisher_two_sided(c1, n1, c2, n2):.3e}'),
        'fisher_tier2_vs_tier3': float(f'{fisher_two_sided(c2, n2, c3, n3):.3e}'),
        'fisher_tier1_vs_tier3': float(f'{fisher_two_sided(c1, n1, c3, n3):.3e}'),
        'fisher_tier1_vs_rest': float(
            f'{fisher_two_sided(c1, n1, c2 + c3, n2 + n3):.3e}'),
        'cochran_armitage_trend': cochran_armitage(
            [c1, c2, c3], [n1, n2, n3], [3, 2, 1]),
    }

    # Model-cluster bootstrap (10 model clusters, 20,000 resamples).
    models = sorted({c['model'] for c in claims})
    by_model = {m: [c for c in claims if c['model'] == m] for m in models}
    rng = random.Random(20270101)
    boot = {'tier1_rate': [], 'tier1_sensitivity': []}
    skipped = 0
    for _ in range(20000):
        sample = []
        for _ in models:
            sample += by_model[rng.choice(models)]
        t1 = [c for c in sample if tiers[c['claim']] == 1]
        if not t1:
            skipped += 1
            continue
        boot['tier1_rate'].append(
            sum(c['verdict'] in MISSTATED for c in t1) / len(t1))
        sm = [c for c in sample if c['verdict'] in MISSTATED]
        boot['tier1_sensitivity'].append(
            sum(c['verdict'] in MISSTATED for c in t1) / len(sm) if sm else 0.0)
    boot_ci = {}
    for k, vals in boot.items():
        vals.sort()
        boot_ci[k] = [round(vals[int(0.025 * len(vals))], 4),
                      round(vals[int(0.975 * len(vals))], 4)]
    boot_ci['resamples_without_tier1'] = skipped

    # Leave-one-model-out.
    lomo = {}
    for m in models:
        sub = [c for c in claims if c['model'] != m]
        t1 = [c for c in sub if tiers[c['claim']] == 1]
        k1 = sum(c['verdict'] in MISSTATED for c in t1)
        sm = sum(c['verdict'] in MISSTATED for c in sub)
        lomo[m] = {
            'tier1_claims': len(t1), 'tier1_misstated': k1,
            'tier1_rate': round(k1 / len(t1), 4) if t1 else None,
            'tier1_sensitivity': round(k1 / sm, 4) if sm else None,
        }
    lomo_sens = [v['tier1_sensitivity'] for v in lomo.values()
                 if v['tier1_sensitivity'] is not None]
    lomo_summary = {
        'tier1_rate_min_max': [
            min(v['tier1_rate'] for v in lomo.values()
                if v['tier1_rate'] is not None),
            max(v['tier1_rate'] for v in lomo.values()
                if v['tier1_rate'] is not None)],
        'tier1_sensitivity_min_max': [min(lomo_sens), max(lomo_sens)],
    }

    # Per-model tier coverage.
    per_model = {}
    for m in models:
        sub = by_model[m]
        per_model[m] = {
            f'tier{t}': sum(1 for c in sub if tiers[c['claim']] == t)
            for t in (1, 2, 3)}
        per_model[m]['tier1_misstated'] = sum(
            1 for c in sub if tiers[c['claim']] == 1
            and c['verdict'] in MISSTATED)

    # Rule variants of tier 1 (verified labels).
    def variant(subset):
        k = sum(c['verdict'] in MISSTATED for c in subset)
        return {
            'n_flagged': len(subset), 'misstated': k,
            'ppv': round(k / len(subset), 4) if subset else None,
            'ppv_cp95': clopper_pearson(k, len(subset)) if subset else None,
            'sensitivity': round(k / 32, 4),
            'flags_per_catch': round(len(subset) / k, 3) if k else None,
        }

    cross = [c for c in claims if c['class'] == 'cross']
    named = [c for c in cross
             if any(cfg in c['claim'].lower() for cfg in CFG)
             or re.search(r's1000000(?!_)', c['claim'].lower())]
    rule_variants = {
        'base_rank_and_quant': variant(by_tier[1]),
        'wide_quantifiers_include_all_across': variant(
            [c for c in cross if RANK.search(c['claim'].lower())
             and QUANT_WIDE.search(c['claim'].lower())]),
        'without_significantly': variant(
            [c for c in cross if RANK.search(c['claim'].lower())
             and QUANT_NO_SIG.search(c['claim'].lower())]),
        'quantifier_only': variant(
            [c for c in cross if QUANT.search(c['claim'].lower())]),
        'comparative_predicate_only': variant(
            [c for c in cross if RANK.search(c['claim'].lower())]),
        'named_rival_config_only': variant(named),
    }
    assert rule_variants['base_rank_and_quant']['n_flagged'] == 21
    assert rule_variants['base_rank_and_quant']['misstated'] == 21

    # Class-definition variants: every subset of the cross claims is still
    # 0-sufficient (cited-set sufficiency 0/41 holds claim by claim).
    sufficient = {c['claim']: c.get('seeds_sufficient', 0) for c in cross}
    assert all(v == 0 for v in sufficient.values())
    class_variants = {}
    def class_variant(name, sub):
        k = sum(c['verdict'] in MISSTATED for c in sub)
        class_variants[name] = {
            'n': len(sub), 'sufficient': 0, 'misstated': k,
            'rate': round(k / len(sub), 4) if sub else None,
            'rate_cp95': clopper_pearson(k, len(sub)) if sub else None,
            'fisher_vs_non_cross_p': float(
                f'{fisher_two_sided(k, len(sub), 4, 36):.3e}') if sub else None,
        }
    class_variant('base_cross_all41', cross)
    class_variant('comparative_predicate_only',
                  [c for c in cross if RANK.search(c['claim'].lower())])
    class_variant('rival_value_only', [c for c in cross if not RANK.search(c['claim'].lower())])
    class_variant('quantified_ranking_tier1', by_tier[1])
    class_variant('named_rival_config_only', named)
    # non-cross reference row
    class_variants['non_cross_reference'] = {
        'n': 36, 'sufficient': None, 'misstated': 4, 'rate': 0.1111,
        'rate_cp95': clopper_pearson(4, 36), 'fisher_vs_non_cross_p': None}

    # Consistency check on the 21 unlisted statements (rule verdicts).
    boundary = json.loads(
        (HERE / 'results' / 'model-audit-summary'
         / 'claim-boundary.json').read_text())
    extra = boundary['extra_catalog']
    assert len(extra) == 21
    ex1 = [x for x in extra if RANK.search(x['span'].lower())
           and QUANT.search(x['span'].lower())]
    ex2 = [x for x in extra if x not in ex1]
    k1 = sum(x['verdict'] == 'overstated' for x in ex1)
    k2 = sum(x['verdict'] == 'overstated' for x in ex2)
    expanded = {
        'source': ('claim-boundary.json extra_catalog (21 blind-extracted '
                   'unlisted statements; programmatic rule verdicts, not '
                   'human labels); same tier rule applied to span text'),
        'tier1': {'n': len(ex1), 'overstated': k1,
                  'supported': len(ex1) - k1,
                  'ppv_overstated': round(k1 / len(ex1), 4) if ex1 else None,
                  'ppv_cp95': clopper_pearson(k1, len(ex1)) if ex1 else None},
        'tier2': {'n': len(ex2), 'overstated': k2,
                  'supported': len(ex2) - k2},
        'pooled_with_77_verified': {
            'tier1': {'n': 21 + len(ex1), 'misstated_or_overstated': 21 + k1,
                      'ppv': round((21 + k1) / (21 + len(ex1)), 4),
                      'ppv_cp95': clopper_pearson(21 + k1, 21 + len(ex1))},
            'tier2': {'n': 20 + len(ex2), 'misstated_or_overstated': 7 + k2,
                      'ppv': round((7 + k2) / (20 + len(ex2)), 4)},
            'tier3': {'n': 36, 'misstated': 4, 'ppv': 0.1111},
        },
        'note': ('All 6 rule-checked overstatements of the 21 unlisted '
                 'statements fall in tier 1; the 3 supported tier-1 spans '
                 'are quantified statements that hold on the runs.  The '
                 'statement list is independent of the claim list, but the '
                 'verdicts are rule-checked: a consistency check, not a '
                 'second validation.'),
    }
    assert (len(ex1), k1, len(ex2), k2) == (9, 6, 12, 0)

    summary = {
        'source': ('cited-subset-support.json classes/verdicts + '
                   'paper/{second,third,fourth}-annotator-labels.csv + '
                   'claim-boundary.json extra_catalog'),
        'rules': {
            'comparative_predicate_regex': RANK.pattern,
            'quantifier_regex': QUANT.pattern,
            'tier1': ('cross-configuration claim with a comparative '
                      'predicate AND a universal, regularity or '
                      'significance qualifier (quantified ranking)'),
            'tier2': ('other cross-configuration claim (descriptive '
                      'rival-value report or unquantified comparison)'),
            'tier3': 'own-value or training-table claim (non-cross)',
            'provenance': ('exploratory, post-hoc deterministic text rule '
                           'chosen on the claim texts after the class split '
                           'existed; not pre-registered; no new label'),
        },
        'n_full_context_claims': len(claims),
        'tier_sizes': {f'tier{t}': len(by_tier[t]) for t in (1, 2, 3)},
        'verdicts_by_tier_verified': verdicts,
        'by_labeling': by_labeling,
        'operating_points_verified': points,
        'workload_catch_curve': {
            'order': 'tier1, then tier2, then tier3; random order within tier',
            'points': curve_pts,
            'normalized_area': round(norm_area, 4),
            'random_normalized_area': random_area,
            'all_checked_normalized_area': 1.0,
        },
        'between_tier_tests': tests,
        'model_cluster_bootstrap95': boot_ci,
        'leave_one_model_out': lomo_summary,
        'per_model': per_model,
        'rule_variants_verified': rule_variants,
        'class_variants': class_variants,
        'expanded_extra21': expanded,
        'note': ('Triage association only: the tier rule is post-hoc and '
                 'overstatement is defined as a quantifier outrunning the '
                 'evidence, so tier-1 precision is partly definitional. '
                 'The non-definitional content is the 4 wrong-valued '
                 'quantified claims in tier 1 and the 13 correct claims '
                 'left in tier 2.  The design cannot separate harder claim '
                 'type from unsupported-by-citations, and no new label, '
                 'model call or observation was made.'),
    }
    return summary


def main():
    summary = evaluate()
    out = (HERE / 'results' / 'model-audit-summary'
           / 'cited-subset-tiers.json')
    out.write_text(json.dumps(summary, indent=1, ensure_ascii=False) + '\n')
    print(json.dumps(summary, indent=1))
    print('wrote', out)


if __name__ == '__main__':
    main()
