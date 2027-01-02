#!/usr/bin/env python3
"""R6 audit of the quantifier--citation mismatch screen: citation-budget
frontier, exact permutation inference, tie-breaking and label-flip
robustness, and the non-definitional (value-error) operating point.

All numbers are deterministic recomputations, exact combinatorial
probabilities or exact expectations from committed files.  No new label,
model call or observation is created.

Blocks written to results/model-audit-summary/cited-subset-audit.json:

1. *Citation-budget frontier* (from the 41 cross-configuration claim rows of
   ``cited-subset-feasibility.json``).  How large a citation cap still
   admits a sufficient cited set, how many citation slots must be reallocated
   from the chosen configuration to rivals to make the list sufficient
   (``additional_ids_to_pad`` swaps; 94 in total), what share of the cited
   slots that is against the observed rival share (4 of 240), what happens
   under weaker coverage definitions, and what a uniformly random six-ID
   allocation from the same 40-run prompt would have achieved (exact
   inclusion--exclusion probability; expected 21.58 of 41 claims sufficient
   against the observed 0/41).

2. *Exact permutation inference*.  Under a random assignment of the 32
   misstated labels over the 77 claims with the tier sizes fixed at
   (21, 20, 36), the tier counts are multivariate hypergeometric (417
   states).  Exact hypergeometric P(21/21 tier-1 misstated), the exact
   two-sided permutation p of the Cochran--Armitage trend statistic (scores
   3/2/1) and the exact permutation p of the catch--workload area (0.7332;
   null mean 0.5065) are reported, with Holm/Benjamini--Hochberg adjustment
   over the six distinct tier-order tests.

3. *Tie-breaking and label-flip robustness*.  For each one-feature ordering
   of Appendix AC the caught@21 count and the normalized area are bounded
   over every possible tie-breaking inside equal-score groups (worst and
   best), alongside the uniform tie-breaking expectation; and the verified
   tier labels are flipped one at a time (77 possible single flips) and at
   minimum distance to report how many label flips would remove the ordering
   advantage, the Fisher significance, the tier-1>tier-2 rate order or the
   exact trend significance.

4. *Dual-endpoint operating points*.  The tier screen is evaluated on three
   endpoints of the 77 full-context claims: any misstatement (32), the
   definition-laden overstatement endpoint (17, the quantifier outrunning
   the evidence) and the definition-free value-error endpoint (15: wrong
   value, wrong unit or wrong attribution).  Cue words of the 17
   overstatements are counted (the three lived cues split the 17 exactly).

Output: results/model-audit-summary/cited-subset-audit.json

    python3 cited_subset_audit.py
"""
import collections
import json
import math
import re

from cited_subset_tiers import (clopper_pearson, fisher_two_sided)

from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
RES = HERE / 'results'
SUMMARY = RES / 'model-audit-summary'

MISSTATED = {'overstated', 'wrong', 'wrong unit', 'wrong attribution'}
STRICT = {'wrong', 'wrong unit', 'wrong attribution'}
CFG = ('s50000_aall', 's50000_aone', 's1000000_aall', 's1000000_aone')

# Same frozen rule/vocabulary as cited_subset_tiers.py (chosen on the claim
# texts, not on the verdicts).
RANK = re.compile(
    r'\b(lowest|highest|lower|higher|better|worse|outperform\w*|'
    r'exceed\w*|above|below|superior|inferior)\b')
QUANT = re.compile(
    r'(consistently|across all|all other|all four|any other|any s\d|'
    r'significantly|in all|every)')

N = (21, 20, 36)          # tier sizes (verified tier rule, 77 claims)
OBS = (21, 7, 4)          # observed misstated per tier
TOTAL_MIS = 32
CAP = 6
POOL = 40                 # ten retrieval runs of each of four configurations


def _load_support():
    return json.loads((SUMMARY / 'cited-subset-support.json').read_text())


def _load_feasibility():
    return json.loads((SUMMARY / 'cited-subset-feasibility.json').read_text())


def tier_of(c):
    if c['class'] != 'cross':
        return 3
    t = c['claim'].lower()
    return 1 if (RANK.search(t) and QUANT.search(t)) else 2


def annotated_claims():
    support = _load_support()
    claims = [dict(c) for c in support['claims']]
    assert len(claims) == 77
    for c in claims:
        c['tier'] = tier_of(c)
        c['mis'] = c['verdict'] in MISSTATED
    return claims


def _ranks(scores):
    groups = collections.defaultdict(list)
    for i, s in enumerate(scores):
        groups[s].append(i)
    return [groups[s] for s in sorted(groups, reverse=True)]


def _expected_curve(scores, mis):
    cum = 0
    area = 0.0
    caught21 = 0.0
    end = 0
    for idx in _ranks(scores):
        n = len(idx)
        k = sum(mis[i] for i in idx)
        area += n * cum + k * (n + 1) / 2.0
        if end < 21:
            rem = 21 - end
            caught21 += k if n <= rem else k * rem / n
        cum += k
        end += n
    assert end == 77
    return round(area / (77 * 32), 4), round(caught21, 2)


def _feats(c):
    t = c['claim']
    return {
        'words': len(t.split()),
        'chars': len(t),
        'numeric_tokens': len(re.findall(r'\d+(?:\.\d+)?', t)),
        'config_names': sum(1 for x in CFG if x in t.lower()),
    }


def score_of(name, claims):
    if name == 'tier_order':
        return [4 - c['tier'] for c in claims]
    if name == 'cross_class':
        return [1 if c['class'] == 'cross' else 0 for c in claims]
    if name == 'rank_and_quant':
        return [1 if (RANK.search(c['claim'].lower())
                      and QUANT.search(c['claim'].lower())) else 0
                for c in claims]
    if name == 'rank_only':
        return [1 if RANK.search(c['claim'].lower()) else 0 for c in claims]
    if name == 'quant_only':
        return [1 if QUANT.search(c['claim'].lower()) else 0 for c in claims]
    if name == 'word_count':
        return [_feats(c)['words'] for c in claims]
    if name == 'char_count':
        return [_feats(c)['chars'] for c in claims]
    if name == 'numeric_tokens':
        return [_feats(c)['numeric_tokens'] for c in claims]
    if name == 'config_names':
        return [_feats(c)['config_names'] for c in claims]
    if name == 'random_order':
        return [0 for c in claims]
    raise KeyError(name)


def budget_frontier():
    feas = _load_feasibility()['coverage_feasibility']
    rows = feas['claims']
    assert len(rows) == 41

    cap_feasible = {}
    for k in range(2, CAP + 1):
        cap_feasible[str(k)] = sum(
            1 for r in rows if r['minimal_sufficient_set_size'] <= k)
    min_dist = collections.Counter(
        r['minimal_sufficient_set_size'] for r in rows)
    assert dict(min_dist) == {4: 25, 2: 11, 3: 5}
    assert cap_feasible == {'2': 11, '3': 16, '4': 41, '5': 41, '6': 41}

    swaps = collections.Counter(r['additional_ids_to_pad'] for r in rows)
    assert dict(swaps) == {3: 23, 1: 11, 2: 7}
    required = sum(r['additional_ids_to_pad'] for r in rows)
    assert required == 94
    slots_lo = sum(r['cited_ids_current_min_max'][0] for r in rows)
    slots_hi = sum(r['cited_ids_current_min_max'][1] for r in rows)
    assert (slots_lo, slots_hi) == (234, 240)
    observed_rival = sum(r['rival_runs_cited'] for r in rows)
    assert observed_rival == 4
    required_share = [round(required / slots_hi, 4),
                      round(required / slots_lo, 4)]
    observed_share = [round(observed_rival / slots_hi, 4),
                      round(observed_rival / slots_lo, 4)]

    # Weaker coverage definitions on the same 41 claims.  Covered rival
    # configurations = compared rivals minus the missing ones.
    any_rival = sum(1 for r in rows if r['rival_runs_cited'] >= 1)
    at_least_half = sum(
        1 for r in rows
        if (len(r['compared']) - len(r['missing_compared_configs']))
        >= math.ceil(len(r['compared']) / 2))
    all_rivals = sum(
        1 for r in rows
        if len(r['compared']) == len(r['missing_compared_configs']) == 0)
    assert (any_rival, at_least_half, all_rivals) == (2, 0, 0)

    # Uniformly random k-ID allocation from the same 40-run prompt.
    def p_sufficient(m, k=CAP, per=10, total=POOL):
        return sum(
            (-1) ** j * math.comb(m, j) * math.comb(total - j * per, k)
            / math.comb(total, k)
            for j in range(0, m + 1))

    p_by_m = {str(m): round(p_sufficient(m), 4) for m in (2, 3, 4)}
    expect = sum(cnt * p_sufficient(m) for m, cnt in min_dist.items())
    assert round(p_by_m['2'], 4) == 0.7007
    assert round(p_by_m['3'], 4) == 0.5662
    assert round(p_by_m['4'], 4) == 0.4416
    assert round(expect, 2) == 21.58

    return {
        'source': ('results/model-audit-summary/cited-subset-feasibility.json '
                   '(41 cross-claim rows; committed classes, records and '
                   'labels only)'),
        'n_cross_claims': 41,
        'cap': CAP,
        'cap_feasibility': cap_feasible,
        'cap_feasibility_share': {
            k: round(v / 41, 4) for k, v in cap_feasible.items()},
        'minimal_sufficient_set_size_dist': {
            str(k): v for k, v in sorted(min_dist.items())},
        'required_swaps_dist': {
            str(k): v for k, v in sorted(swaps.items())},
        'required_swaps_total': required,
        'required_swaps_mean': round(required / 41, 4),
        'cited_id_slots_min': slots_lo,
        'cited_id_slots_max': slots_hi,
        'required_rival_share_of_cited_slots': required_share,
        'observed_rival_run_citations': observed_rival,
        'observed_rival_share_of_cited_slots': observed_share,
        'rival_share_shortfall_factor': round(
            (required / slots_hi) / (observed_rival / slots_hi), 1),
        'coverage_definition_sensitivity': {
            'n': 41,
            'any_rival_run_cited': any_rival,
            'at_least_half_of_compared_rivals_cited': at_least_half,
            'all_compared_rivals_cited': all_rivals,
        },
        'random_allocation_baseline': {
            'draw_size': CAP,
            'pool_runs': POOL,
            'runs_per_configuration': 10,
            'p_sufficient_by_minimal_set_size': p_by_m,
            'expected_sufficient_claims': round(expect, 2),
            'expected_sufficient_share': round(expect / 41, 4),
            'observed_sufficient_claims': 0,
        },
        'coverage_budget_lemma': (
            'Given a prompt that holds at least one run of every compared '
            'configuration and a k-ID citation cap, a sufficient citation set '
            '(at least one run of every compared configuration: the chosen one '
            'plus each rival) exists iff k >= m, and any sufficient list of '
            'length k spends at least m-1 slots on rival configurations '
            '(rival share >= (m-1)/k); under one-sided citation the sufficient '
            'share is zero.  Observed: m = 2, 3, 4 for 11/5/25 claims, k = 6, '
            'required rival share 94/240 = 39.2%, observed 4/240 = 1.7%.'),
        'note': (
            'All counts are recomputed from committed claim classes, verdicts '
            'and answer citation lists; no new label, call or observation. '
            'Sufficiency is the structural coverage definition of the paper '
            '(one cited run of every compared configuration); it does not '
            'say that citing a rival run would make a claim true.'),
    }


def _hyper_states(total):
    states = []
    for x1 in range(0, min(N[0], total) + 1):
        for x2 in range(0, min(N[1], total - x1) + 1):
            x3 = total - x1 - x2
            if 0 <= x3 <= N[2]:
                p = (math.comb(N[0], x1) * math.comb(N[1], x2)
                     * math.comb(N[2], x3) / math.comb(sum(N), total))
                states.append((x1, x2, x3, p))
    return states


def _area_norm(x1, x2, x3):
    total = x1 + x2 + x3
    if total == 0:
        return 0.0
    s = 0.0
    for k in range(1, 78):
        if k <= 21:
            c = x1 * k / 21
        elif k <= 41:
            c = x1 + x2 * (k - 21) / 20
        else:
            c = x1 + x2 + x3 * (k - 41) / 36
        s += c
    return s / (77 * total)


def _ca_exact(states, obs):
    T = lambda st: 3 * st[0] + 2 * st[1] + st[2]
    et = sum(p * T(st) for *st, p in
             [(s[0], s[1], s[2], s[3]) for s in states])
    t_obs = T(obs)
    two = sum(p for x1, x2, x3, p in states
              if abs((3 * x1 + 2 * x2 + x3) - et)
              >= abs(t_obs - et) - 1e-12)
    one = sum(p for x1, x2, x3, p in states
              if (3 * x1 + 2 * x2 + x3) >= t_obs - 1e-12)
    return round(et, 4), two, one


def _trend_two_sided(total, obs):
    states = _hyper_states(total)
    et = sum(p * (3 * x1 + 2 * x2 + x3) for x1, x2, x3, p in states)
    t_obs = 3 * obs[0] + 2 * obs[1] + obs[2]
    return sum(p for x1, x2, x3, p in states
               if abs((3 * x1 + 2 * x2 + x3) - et)
               >= abs(t_obs - et) - 1e-12)


def exact_inference(claims):
    tiers_json = json.loads((SUMMARY / 'cited-subset-tiers.json').read_text())
    states = _hyper_states(TOTAL_MIS)
    assert round(sum(s[3] for s in states), 12) == 1.0
    assert len(states) == 417

    et, ca_two, ca_one = _ca_exact(states, OBS)
    # P(all 21 tier-1 claims misstated) = P(X1 = 21) = P(X1 >= 21): the
    # remaining 11 misstated labels may sit anywhere in tiers 2 and 3.
    p_tier1_all = (math.comb(N[0], 21) * math.comb(77 - N[0], TOTAL_MIS - 21)
                   / math.comb(77, TOTAL_MIS))
    # Probability of the exact observed count state (21, 7, 4).
    p_obs_state = (math.comb(N[0], 21) * math.comb(N[1], 7)
                   * math.comb(N[2], 4) / math.comb(77, TOTAL_MIS))
    assert round(p_tier1_all, 13) == round(3.2282616402208665e-11, 13)
    assert round(p_obs_state, 14) == round(9.899961166395167e-13, 14)
    obs_area = _area_norm(*OBS)
    assert round(obs_area, 4) == 0.7332
    area_null = sum(p * _area_norm(x1, x2, x3) for x1, x2, x3, p in states)
    assert round(area_null, 4) == 0.5065
    p_area = sum(p for x1, x2, x3, p in states
                 if _area_norm(x1, x2, x3) >= obs_area - 1e-12)

    asym = tiers_json['between_tier_tests']['cochran_armitage_trend']
    assert asym['z'] == 6.411

    # Six distinct tier-order tests: the four Fisher tests of Appendix AB
    # (tier-1 vs. tier-2, tier-1 vs. tier-3, tier-1 vs. rest, tier-2 vs.
    # tier-3) plus the two exact permutation tests added here.  (The
    # hypergeometric P(X1 = 21) equals the tier-1-vs-rest Fisher p, so it
    # is not counted twice.)
    tests = {
        'fisher_tier1_vs_tier3':
            tiers_json['between_tier_tests']['fisher_tier1_vs_tier3'],
        'fisher_tier1_vs_tier2':
            tiers_json['between_tier_tests']['fisher_tier1_vs_tier2'],
        'fisher_tier1_vs_rest':
            tiers_json['between_tier_tests']['fisher_tier1_vs_rest'],
        'fisher_tier2_vs_tier3':
            tiers_json['between_tier_tests']['fisher_tier2_vs_tier3'],
        'ca_trend_exact_two_sided': float(f'{ca_two:.3e}'),
        'area_exact_permutation': float(f'{p_area:.3e}'),
    }
    assert tests['fisher_tier1_vs_rest'] == float(f'{p_tier1_all:.3e}')
    # Holm (family-wise) and Benjamini-Hochberg (FDR) over the 7 tier tests,
    # ordered by raw p (ties keep the insertion order above).
    items = sorted(tests.items(), key=lambda kv: kv[1])
    m = len(items)
    holm = {}
    running = 0.0
    for i, (name, p) in enumerate(items, start=1):
        adj = min(1.0, (m - i + 1) * p)
        running = max(running, adj)
        holm[name] = round(running, 6)
    bh = {}
    running = 1.0
    for i in range(m, 0, -1):
        name, p = items[i - 1]
        running = min(running, p * m / i)
        bh[name] = round(running, 6)
    holm_reject = sorted(k for k in tests if holm[k] < 0.05)
    bh_reject = sorted(k for k in tests if bh[k] < 0.05)
    # The largest raw p (tier-2 vs. tier-3 Fisher, 0.0415) is below 0.05, so
    # both Holm and BH reject all six tier-family tests.
    assert len(holm_reject) == 6 and len(bh_reject) == 6
    assert holm['fisher_tier2_vs_tier3'] == 0.0415

    return {
        'source': ('results/model-audit-summary/cited-subset-support.json '
                   '(77 verified full-context labels) and cited-subset-'
                   'tiers.json (between-tier tests)'),
        'tier_sizes': list(N),
        'tier_misstated': list(OBS),
        'total_misstated': TOTAL_MIS,
        'hypergeometric_state_space': len(states),
        'hypergeom_p_observed_state': float(f'{p_obs_state:.3e}'),
        'hypergeom_p_tier1_all21': float(f'{p_tier1_all:.3e}'),
        'ca_statistic_observed': 3 * 21 + 2 * 7 + 4,
        'ca_statistic_null_mean': et,
        'ca_exact_p_two_sided': float(f'{ca_two:.3e}'),
        'ca_exact_p_one_sided': float(f'{ca_one:.3e}'),
        'ca_asymptotic_z': asym['z'],
        'ca_asymptotic_p_two_sided': asym['p_two_sided'],
        'area_observed': 0.7332,
        'area_null_mean': round(area_null, 4),
        'area_exact_p_ge_observed': float(f'{p_area:.3e}'),
        'tier_test_family': {
            'tests': tests,
            'm': m,
            'holm_adjusted': holm,
            'bh_adjusted': bh,
            'holm_reject': holm_reject,
            'bh_reject': bh_reject,
        },
        'note': ('Exact permutation null: the 32 misstated labels are placed '
                 'uniformly over the 77 claims with the tier sizes (21, 20, '
                 '36) fixed (multivariate hypergeometric, 417 states).  The '
                 'Cochran-Armitage statistic uses scores 3/2/1; two-sided p '
                 'sums states at least as far from the null mean as the '
                 'observed 81 (null mean 57.77).  The normalized area '
                 'expectation reproduces the random-order baseline 0.5065.  '
                 'Holm/BH apply to the six distinct tier-family tests (the '
                 'four Fisher tests of Appendix AB plus the two exact tests '
                 'here; the hypergeometric probability equals the tier-1-vs-'
                 'rest Fisher p and is not counted twice).'),
    }


def tiebreak_bounds(claims):
    mis = [c['mis'] for c in claims]
    feas = _load_feasibility()['triage_baselines']['orderings']
    out = {}
    for name in ('tier_order', 'rank_and_quant', 'quant_only', 'cross_class',
                 'rank_only', 'word_count', 'char_count', 'config_names',
                 'numeric_tokens', 'random_order'):
        scores = score_of(name, claims)
        exp_area, exp21 = _expected_curve(scores, mis)
        assert exp_area == feas[name]['normalized_area_expected'], name
        assert exp21 == feas[name]['caught_at_21_expected'], name

        worst21 = best21 = 0
        end = 0
        for idx in _ranks(scores):
            n = len(idx)
            k = sum(mis[i] for i in idx)
            if end >= 21:
                break
            rem = 21 - end
            if n <= rem:
                worst21 += k
                best21 += k
            else:
                worst21 += max(0, k - (n - rem))
                best21 += min(k, rem)
            end += n

        def area_bound(first):
            seq = []
            for idx in _ranks(scores):
                pos = [True] * sum(mis[i] for i in idx)
                neg = [False] * (len(idx) - len(pos))
                seq += (pos + neg) if first else (neg + pos)
            caught = tot = 0
            for v in seq:
                caught += int(v)
                tot += caught
            return tot / (77 * 32)

        out[name] = {
            'expected_caught_at_21': exp21,
            'worst_caught_at_21': worst21,
            'best_caught_at_21': best21,
            'expected_area': exp_area,
            'worst_area': round(area_bound(False), 4),
            'best_area': round(area_bound(True), 4),
        }
    assert out['tier_order']['worst_caught_at_21'] == 21
    assert out['tier_order']['best_caught_at_21'] == 21
    assert out['quant_only']['worst_caught_at_21'] == 20
    assert out['quant_only']['best_caught_at_21'] == 21
    assert out['cross_class']['worst_caught_at_21'] == 8
    assert out['word_count']['worst_caught_at_21'] == 8
    assert out['char_count']['worst_caught_at_21'] == 9
    return {
        'source': ('results/model-audit-summary/cited-subset-support.json; '
                   'same deterministic one-feature orderings as Appendix AC'),
        'orderings': out,
        'note': ('expected_* is the uniform random tie-breaking expectation '
                 '(identical to Appendix AC); worst/best bound the count and '
                 'the area over every possible ordering inside an equal-score '
                 'group (misstated claims last for the worst case, first for '
                 'the best).  rank_and_quant is the binary predicate-and-'
                 'qualifier member of the tier rule itself.'),
    }


def flip_perturbation(claims):
    def area(x1, x2, x3):
        return _area_norm(x1, x2, x3)

    def fisher(a, b):
        return fisher_two_sided(a, 21, b, 20)

    def trend(a, b, c):
        return _trend_two_sided(a + b + c, (a, b, c))

    single = []
    for i, direction in ((0, -1), (1, -1), (2, -1),
                         (0, 1), (1, 1), (2, 1)):
        if direction == 1 and OBS[i] >= N[i]:
            continue
        if direction == -1 and OBS[i] <= 0:
            continue
        st = list(OBS)
        st[i] += direction
        st = tuple(st)
        single.append({
            'tier': i + 1,
            'direction': 'misstated->correct' if direction < 0
                         else 'correct->misstated',
            'flips': N[i] - OBS[i] if direction == 1 else OBS[i],
            'counts': list(st),
            'fisher_tier1_vs_tier2': float(f'{fisher(st[0], st[1]):.3e}'),
            'area_normalized': round(area(*st), 4),
            'trend_exact_two_sided': float(f'{trend(*st):.3e}'),
        })
    pmax = max(float(x['fisher_tier1_vs_tier2']) for x in single)
    tmax = max(float(x['trend_exact_two_sided']) for x in single)
    amin = min(x['area_normalized'] for x in single)
    amax = max(x['area_normalized'] for x in single)
    assert f'{pmax:.3e}' == '5.059e-05'
    assert f'{tmax:.3e}' == '1.774e-10'
    assert (amin, amax) == (0.7182, 0.7491)

    def flips(st):
        return sum(abs(st[i] - OBS[i]) for i in range(3))

    states = [(a, b, c) for a in range(N[0] + 1)
              for b in range(N[1] + 1) for c in range(N[2] + 1)]
    crit = {
        'area_below_second_best_0.6983':
            lambda st: area(*st) < 0.6983,
        'fisher_tier1_vs_tier2_p_gt_0.05':
            lambda st: fisher(st[0], st[1]) > 0.05,
        'tier1_rate_le_tier2_rate':
            lambda st: st[0] / 21 <= st[1] / 20,
        'trend_exact_p_gt_0.05':
            lambda st: trend(*st) > 0.05,
    }
    mins = {}
    for name, fn in crit.items():
        cands = [st for st in states if fn(st)]
        d = min(flips(st) for st in cands)
        ex = sorted(st for st in cands if flips(st) == d)[:3]
        mins[name] = {'min_flips': d, 'examples': [list(x) for x in ex]}
    assert mins['area_below_second_best_0.6983']['min_flips'] == 3
    assert mins['fisher_tier1_vs_tier2_p_gt_0.05']['min_flips'] == 7
    assert mins['tier1_rate_le_tier2_rate']['min_flips'] == 13
    assert mins['trend_exact_p_gt_0.05']['min_flips'] == 15

    return {
        'source': ('results/model-audit-summary/cited-subset-support.json '
                   '(77 verified labels; tier counts 21/7/4)'),
        'single_flip_types': single,
        'single_flip_envelope': {
            'fisher_tier1_vs_tier2_max': float(f'{pmax:.3e}'),
            'trend_exact_two_sided_max': float(f'{tmax:.3e}'),
            'area_normalized_min': amin,
            'area_normalized_max': amax,
            'all_single_flips_keep_area_above_0.6983': amin > 0.6983,
        },
        'min_flips_to_boundary': mins,
        'note': ('A flip changes one verified claim label (misstated <-> not '
                 'misstated).  A single flip can move a misstated claim to '
                 'the correct class or the reverse in any tier; the minimum '
                 'flip distance is searched over all count states (21 x 20 x '
                 '36).  The 0.6983 boundary is the expected area of the '
                 'next-best ordering (predicate and qualifier, Appendix AC).'),
    }


def _op(claims, pos, flag):
    tp = sum(1 for c in claims if pos(c) and flag(c))
    fp = sum(1 for c in claims if not pos(c) and flag(c))
    fn = sum(1 for c in claims if pos(c) and not flag(c))
    tn = len(claims) - tp - fp - fn

    def rate(k, n):
        return round(k / n, 4) if n else None

    def cp(k, n):
        return clopper_pearson(k, n) if n else None

    return {
        'tp': tp, 'fp': fp, 'fn': fn, 'tn': tn, 'flagged': tp + fp,
        'sensitivity': rate(tp, tp + fn), 'sensitivity_cp95': cp(tp, tp + fn),
        'specificity': rate(tn, tn + fp), 'specificity_cp95': cp(tn, tn + fp),
        'ppv': rate(tp, tp + fp), 'ppv_cp95': cp(tp, tp + fp),
        'npv': rate(tn, tn + fn), 'npv_cp95': cp(tn, tn + fn),
    }


def dual_endpoint(claims):
    flags = {
        'tier1_only': lambda c: c['tier'] == 1,
        'tier1_tier2': lambda c: c['tier'] in (1, 2),
        'all': lambda c: True,
    }
    positives = {
        'any_misstatement': lambda c: c['verdict'] in MISSTATED,
        'overstatement_only': lambda c: c['verdict'] == 'overstated',
        'value_error_only': lambda c: c['verdict'] in STRICT,
    }
    ends = {}
    for en, ep in positives.items():
        ends[en] = {
            'positives': sum(ep(c) for c in claims),
            'operating_points': {
                fn: _op(claims, ep, ff) for fn, ff in flags.items()},
        }
    assert ends['any_misstatement']['positives'] == 32
    assert ends['overstatement_only']['positives'] == 17
    assert ends['value_error_only']['positives'] == 15
    v1 = ends['value_error_only']['operating_points']['tier1_only']
    assert (v1['tp'], v1['fp'], v1['fn'], v1['tn']) == (4, 17, 11, 45)
    assert v1['sensitivity'] == 0.2667 and v1['ppv'] == 0.1905
    ve = ends['value_error_only']['operating_points']['tier1_tier2']
    assert (ve['tp'], ve['fp'], ve['fn'], ve['tn']) == (11, 30, 4, 32)
    o1 = ends['overstatement_only']['operating_points']['tier1_only']
    assert (o1['tp'], o1['fp'], o1['fn'], o1['tn']) == (17, 4, 0, 56)

    overstated = [c for c in claims if c['verdict'] == 'overstated']
    cues = {
        'consistently': sum(1 for c in overstated
                            if 'consistently' in c['claim'].lower()),
        'across_all': sum(1 for c in overstated
                          if 'across all' in c['claim'].lower()),
        'significantly': sum(1 for c in overstated
                             if 'significantly' in c['claim'].lower()),
    }
    assert cues == {'consistently': 7, 'across_all': 6,
                    'significantly': 4}
    assert sum(cues.values()) == 17
    wrong_tier1 = [c for c in claims
                   if c['tier'] == 1 and c['verdict'] in STRICT]
    assert len(wrong_tier1) == 4 and all(
        c['model'] == 'DeepSeek-V3.2' for c in wrong_tier1)

    verdicts = {
        f'tier{t}': dict(sorted(collections.Counter(
            c['verdict'] for c in claims if c['tier'] == t).items()))
        for t in (1, 2, 3)
    }
    return {
        'source': ('results/model-audit-summary/cited-subset-support.json '
                   '(77 verified full-context claims)'),
        'n_claims': len(claims),
        'verdicts_by_tier': verdicts,
        'endpoints': ends,
        'tier1_overstatement_cues': cues,
        'tier1_wrong_value_claims': {
            'n': 4, 'models': sorted({c['model'] for c in wrong_tier1})},
        'note': ('The overstatement endpoint (17 positives, all in tier 1) '
                 'is definition-laden: an overstatement is a quantifier '
                 'outrunning the evidence.  The value-error endpoint (15 '
                 'positives: wrong value, wrong unit or wrong attribution) '
                 'contains no overstatement.  On that endpoint the tier-1 '
                 'screen catches 4/15 (PPV 19.0%) and tiers 1+2 catch 11/15 '
                 'at 53.2% of claims flagged.  Intervals are exact '
                 'Clopper-Pearson 95%.  The three cue words split the 17 '
                 'overstatements exactly (no claim carries two of them).'),
    }


def evaluate():
    claims = annotated_claims()
    assert collections.Counter(c['tier'] for c in claims) == {
        1: 21, 2: 20, 3: 36}
    assert sum(c['mis'] for c in claims) == 32
    return {
        'source': ('results/model-audit-summary/cited-subset-support.json; '
                   'cited-subset-feasibility.json; cited-subset-tiers.json; '
                   'paper/{second,third,fourth}-annotator-labels.csv (frozen '
                   'tier rule)'),
        'budget_frontier': budget_frontier(),
        'exact_permutation_inference': exact_inference(claims),
        'tiebreak_bounds': tiebreak_bounds(claims),
        'label_flip_perturbation': flip_perturbation(claims),
        'dual_endpoint_operating_points': dual_endpoint(claims),
        'note': ('R6 deterministic audit from committed files only; no new '
                 'label, model call or observation.'),
    }


def main():
    s = evaluate()
    out = SUMMARY / 'cited-subset-audit.json'
    out.write_text(json.dumps(s, indent=1, ensure_ascii=False) + '\n')
    b = s['budget_frontier']
    print('budget frontier: cap feasible', b['cap_feasibility'],
          'required swaps', b['required_swaps_total'],
          'rival share required', b['required_rival_share_of_cited_slots'],
          'observed', b['observed_rival_share_of_cited_slots'],
          'random expected', b['random_allocation_baseline']
          ['expected_sufficient_claims'])
    e = s['exact_permutation_inference']
    print('exact: hypergeom', e['hypergeom_p_tier1_all21'],
          'CA two-sided', e['ca_exact_p_two_sided'],
          'area', e['area_exact_p_ge_observed'])
    f = s['label_flip_perturbation']
    print('flip envelope', f['single_flip_envelope'])
    print('min flips', {k: v['min_flips']
                        for k, v in f['min_flips_to_boundary'].items()})
    d = s['dual_endpoint_operating_points']['endpoints']
    print('value-error tier1', d['value_error_only']['operating_points']
          ['tier1_only'])
    print('wrote', out)


if __name__ == '__main__':
    main()
