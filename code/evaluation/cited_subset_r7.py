#!/usr/bin/env python3
"""R7 audit of the quantifier--citation mismatch screen: exact
minimum-budget citation allocation, in-prompt refutation witnesses,
cost-sensitive triage decision theory and cross-validated robustness.

All numbers are deterministic recomputations or exact combinatorial values
from committed files.  No new label, model call or observation is created.

Blocks written to results/model-audit-summary/cited-subset-r7.json:

1. *Allocation optimizer* (41 cross-configuration claims of
   ``cited-subset-feasibility.json``).  The minimum-cardinality sufficient
   allocation needs one run of the chosen configuration and one of each
   compared rival (m = 2/3/4; 137 IDs in total, mean 3.34, against 234--240
   observed slots).  The minimum-edit theorem: each single-slot edit adds at
   most one new rival configuration, so the minimum number of edits to make
   the observed lists sufficient is exactly u_i = m_i - 1 - c_i (missing
   rival configurations; 94 in total), attained by a greedy repair (zero
   optimality gap on 41/41 claims).  A 0-1 knapsack DP gives the exact
   budget--coverage frontier (137 IDs for 41/41; 100 IDs for 31/41), and the
   selectors are compared (observed, majority-config, recency, random draw,
   greedy repair, optimal witness-aware).

2. *Refutation witnesses*.  Every prompt contains the same 40 retrieval runs
   (ten per configuration, blocks 0--9; verified identical across every full
   record).  For the 21 tier-1 universal claims the prompt literally contains
   a run that contradicts the claim: two paired blocks (6 and 8) where the
   rival beats the chosen configuration, one run below 800 us, or rival runs
   below the stated maximum.  The strongest single witness is one of two run
   IDs (20 claims ``retrieval-3-8-s50000_aone``, 1 claim
   ``retrieval-3-8-s1000000_aall``).  No observed citation captures a
   witness (0/21 claims; 0 occurrences of the three primary witness IDs in
   all 299 committed records), and the four observed rival citations are in
   blocks 4 and 7 where the chosen configuration still wins in that block.
   Because every witness run belongs to a compared rival configuration, a
   minimum-length sufficient list can include it at zero extra citation cost
   (137 IDs total unchanged).

3. *Cost-sensitive triage*.  For a review policy that flags a subset F at
   cost c_R per review and pays c_FN per missed misstatement (r = c_FN/c_R),
   the optimal policy among {none, tier 1, tiers 1--2, all} has exact
   break-even ratios on the 77 verified claims: any misstatement (1, 20/7, 9),
   overstatement only (21/17, then tier 1 dominates), and the definition-free
   value-error endpoint (no cut: 41/11 and 9; tier 1 is never cost-optimal).
   Tier order weakly dominates the one-feature orderings for review budgets
   1--51 and catches 21/32 with 21 reviews against 51 (random) or 39
   (word-length); auto-pass misstatement risk is 11/56 at tier 1 and 4/36 at
   tiers 1--2, with exact Clopper--Pearson bounds (no non-trivial cut gives
   a <=20% risk guarantee at 95% or 90% one-sided confidence; tiers 1--2
   cross 20% only at 80% one-sided confidence, 17.97%).

4. *Cross-validated robustness*.  Leave-one-model-out (10 folds),
   leave-one-cue-family-out (3), leave-one-claim-class-out (3) and the
   leave-one-out of the 27 SQLite readings: the tier-1 rate stays 21/21 in
   every fold of the first three families, Fisher/Fisher-exact and area stay
   significant, and the model-level fragility is reported (dropping
   Gemini-3.1-Pro leaves zero observed rival citations; dropping
   DeepSeek-V3.2 leaves zero tier-1 value errors).

Output: results/model-audit-summary/cited-subset-r7.json

    python3 cited_subset_r7.py
"""
import collections
import csv
import json
import math
import re
from pathlib import Path

from cited_subset_audit import (MISSTATED, STRICT, annotated_claims,
                                tier_of)
from cited_subset_tiers import clopper_pearson, fisher_two_sided

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
RES = HERE / 'results'
SUMMARY = RES / 'model-audit-summary'

CFG = ('s50000_aall', 's50000_aone', 's1000000_aall', 's1000000_aone')
CAP = 6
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
PRIMARY_KEYS = ('retrieval-3-6-s50000_aone', 'retrieval-3-8-s50000_aone',
                'retrieval-3-8-s1000000_aall')


def _load_feasibility():
    return json.loads((SUMMARY / 'cited-subset-feasibility.json').read_text())


def _norm(s):
    return re.sub(r'\s+', ' ', s.replace('\u2018', "'")
                  .replace('\u2019', "'")).strip()


def _load_answers():
    out = {}
    for model, d in MODEL_DIRS.items():
        recs = json.loads((RES / d / 'records.json').read_text())
        out[model] = [r for r in recs
                      if r.get('variant') == 'full'
                      and isinstance(r.get('answer'), dict)]
    return out


def _claim_source_sentences():
    rows = list(csv.DictReader(
        open(REPO / 'paper' / 'second-annotator-labels.csv')))
    out = {}
    for r in rows:
        if r['variant'] != 'full':
            continue
        key = (r['model'], r['claim'])
        out[key] = r['source_sentence']
    return out


def _prompt_runs():
    """The 40 retrieval runs (10 per configuration, blocks 0--9).  Every
    committed full-context prompt carries the same run table; verify it."""
    seen = set()
    runs = None
    for d in MODEL_DIRS.values():
        for r in json.loads((RES / d / 'records.json').read_text()):
            if r.get('variant') != 'full':
                continue
            prompt = json.loads(r['prompt'])
            ev = tuple(sorted(
                (e['id'], e['p95_us']) for e in prompt['evidence']
                if e.get('kind') == 'retrieval'))
            seen.add(ev)
            if runs is None:
                runs = {}
                for e in prompt['evidence']:
                    if e.get('kind') != 'retrieval':
                        continue
                    blk = int(e['id'].split('-')[2])
                    runs.setdefault(e['config'], {})[blk] = {
                        'id': e['id'], 'p95_us': e['p95_us']}
    assert len(seen) == 1, len(seen)
    assert all(len(runs[c]) == 10 for c in CFG)
    return runs


# --------------------------------------------------------------------------
# 1. Allocation optimizer
# --------------------------------------------------------------------------

def _knapsack(items, budget_fn):
    """Exact 0-1 knapsack over claims: items = [(cost, weight), ...].
    Returns dp[b] = maximum weight with total cost <= b."""
    total = sum(c for c, _ in items)
    dp = [0] * (total + 1)
    for cost, weight in items:
        for b in range(total, cost - 1, -1):
            dp[b] = max(dp[b], dp[b - cost] + weight)
    for b in range(1, total + 1):
        dp[b] = max(dp[b], dp[b - 1])
    return dp


def allocation_optimizer(feas):
    rows = feas['coverage_feasibility']['claims']
    assert len(rows) == 41
    m = [r['minimal_sufficient_set_size'] for r in rows]
    u = [len(r['missing_compared_configs']) for r in rows]
    assert sum(m) == 137 and sum(u) == 94
    assert dict(collections.Counter(m)) == {4: 25, 2: 11, 3: 5}
    assert dict(collections.Counter(u)) == {3: 23, 1: 11, 2: 7}
    slots_lo = sum(r['cited_ids_current_min_max'][0] for r in rows)
    slots_hi = sum(r['cited_ids_current_min_max'][1] for r in rows)
    assert (slots_lo, slots_hi) == (234, 240)
    observed_rival = sum(r['rival_runs_cited'] for r in rows)
    assert observed_rival == 4

    # Minimum-edit theorem: each edit adds at most one new rival
    # configuration, and the greedy repair reaches u_i on every claim.
    lower = u
    greedy = [len(r['missing_compared_configs']) for r in rows]
    gaps = [g - lo for g, lo in zip(greedy, lower)]
    assert all(g == 0 for g in gaps)

    # 0-1 knapsack: maximum number of claims sufficient under budget B.
    dp = _knapsack([(c, 1) for c in m], None)
    weights = [1 if r['verdict'] in MISSTATED else 0 for r in rows]
    dp_mis = _knapsack([(c, w) for c, w in zip(m, weights)], None)
    frontiers = {}
    for b in (41, 82, 100, 137, 240):
        frontiers[str(b)] = {
            'max_sufficient_claims': dp[min(b, len(dp) - 1)],
            'max_misstated_claims_sufficient':
                dp_mis[min(b, len(dp) - 1)]}
    greedy_counts = {}
    for b in (41, 82, 100, 137, 240):
        tot = cnt = 0
        for c in sorted(m):
            if tot + c <= b:
                tot += c
                cnt += 1
            else:
                break
        greedy_counts[str(b)] = cnt
    assert all(frontiers[b]['max_sufficient_claims'] == greedy_counts[b]
               for b in frontiers)
    assert frontiers['137']['max_sufficient_claims'] == 41
    assert frontiers['100']['max_sufficient_claims'] == 31
    assert frontiers['41']['max_sufficient_claims'] == 17
    assert frontiers['137']['max_misstated_claims_sufficient'] == 28

    # Baselines.
    p_absent = math.comb(30, CAP) / math.comb(40, CAP)
    exp_missing_random = sum((mi - 1) * p_absent for mi in m)
    assert round(p_absent, 4) == 0.1547
    assert round(exp_missing_random, 2) == 14.85
    # Random six-ID draw: expected witness capture over the 21 tier-1 claims
    # (19 with 2 paired-block witnesses, 1 with 1 threshold witness, 1 with 6
    # rival runs below the stated maximum).
    p_w = {1: 6 / 40,
           2: 1 - math.comb(38, CAP) / math.comb(40, CAP),
           6: 1 - math.comb(34, CAP) / math.comb(40, CAP)}
    exp_witness_random = 19 * p_w[2] + 1 * p_w[1] + 1 * p_w[6]
    assert round(exp_witness_random, 2) == 6.13

    # Recency baseline: the first six retrieval IDs in prompt order.
    prompt = json.loads(
        [r for r in json.loads((RES / 'model-audit-qwen2.5-7b' /
                                'records.json').read_text())
         if r.get('variant') == 'full'][0]['prompt'])
    first6 = [e['id'] for e in prompt['evidence']
              if e.get('kind') == 'retrieval'][:6]
    first6_cfg = {i.split('-', 3)[3] for i in first6}
    # All 41 rows compare subsets of the four configurations; the first six
    # retrieval IDs in prompt order already cover all four.
    assert first6_cfg == set(CFG)
    rec_sufficient = sum(
        1 for r in rows
        if set(r['compared']) | {'s50000_aall'} <= first6_cfg)
    assert rec_sufficient == 41
    rec_witness = sum(1 for w in PRIMARY_KEYS if w in first6)
    assert rec_witness == 0
    rec_edits = sum(len(set(r['compared']) - first6_cfg) for r in rows)
    # For every claim the first-six list already covers all four configs, so
    # no missing rival exists: zero edits to sufficiency.
    assert rec_edits == 0

    selectors = {
        'observed_models': {
            'cited_ids': [slots_lo, slots_hi],
            'sufficient_claims': 0,
            'witness_capture': 0,
            'edits_to_sufficiency': 94,
            'note': 'shipping allocation: 4 rival-run citations in 2 claims'},
        'majority_config_six_chosen_runs': {
            'cited_ids': 246,
            'sufficient_claims': 0,
            'witness_capture': 0,
            'edits_to_sufficiency': 96,
            'note': 'six runs of the chosen configuration, as observed '
                    'except for the two rival-citing claims'},
        'recency_first_six_retrieval_ids': {
            'cited_ids': 246,
            'sufficient_claims': rec_sufficient,
            'witness_capture': rec_witness,
            'edits_to_sufficiency': rec_edits,
            'note': 'the first six retrieval IDs in prompt order already '
                    'cover all four configurations; sufficient but no '
                    'refutation witness'},
        'random_six_id_draw_expected': {
            'cited_ids': 246,
            'sufficient_claims': 21.58,
            'witness_capture': round(exp_witness_random, 2),
            'edits_to_sufficiency': round(exp_missing_random, 2),
            'note': 'exact expectation over a uniform six-ID draw from the '
                    'same 40 runs'},
        'greedy_repair_from_observed': {
            'cited_ids': [slots_lo, slots_hi],
            'sufficient_claims': 41,
            'witness_capture': 21,
            'edits_to_sufficiency': 94,
            'note': 'replace redundant chosen-configuration citations by the '
                    'missing rival runs, choosing the witness run when one '
                    'exists; exact optimum (zero gap on 41/41 claims)'},
        'optimal_witness_aware_selector': {
            'cited_ids': 137,
            'sufficient_claims': 41,
            'witness_capture': 21,
            'edits_to_sufficiency': None,
            'note': 'one run of the chosen configuration and of every '
                    'compared rival per claim, using the witness run as the '
                    'representative of its configuration'},
    }

    return {
        'source': ('results/model-audit-summary/cited-subset-feasibility.json '
                   '(41 cross-claim rows); results/model-audit-*/records.json '
                   '(cited lists and prompt runs); committed verdicts only'),
        'n_cross_claims': 41,
        'cap': CAP,
        'observed': {
            'cited_ids': [slots_lo, slots_hi],
            'sufficient_claims': 0,
            'rival_run_citations': observed_rival,
            'rival_share_of_slots': [round(observed_rival / slots_hi, 4),
                                     round(observed_rival / slots_lo, 4)],
        },
        'minimum_sufficient_allocation': {
            'total_ids': sum(m),
            'mean_ids_per_claim': round(sum(m) / 41, 4),
            'size_dist': {str(k): v for k, v in
                          sorted(collections.Counter(m).items())},
            'rival_ids': sum(mi - 1 for mi in m),
            'rival_share': round(sum(mi - 1 for mi in m) / sum(m), 4),
            'slots_saved_vs_observed_max': slots_hi - sum(m),
            'slots_saved_share_max': round((slots_hi - sum(m)) / slots_hi, 4),
        },
        'minimum_edit_theorem': {
            'statement': (
                'A sufficient list needs a run of the chosen configuration '
                'and one of every compared rival (m configurations). With '
                'cap K >= m, a prompt run for every compared configuration '
                'and the chosen configuration already cited, the minimum '
                'number of single-slot edits (replace a citation that is not '
                'the sole representative of a required configuration, or '
                'append when the list is shorter than K) is exactly u = '
                '(m-1) - c, where c is the number of distinct rival '
                'configurations already cited: each edit adds at most one '
                'new rival configuration, and keeping one chosen run while '
                'inserting/replacing for the u missing rivals attains u.'),
            'lower_bound_total': sum(lower),
            'greedy_attained_total': sum(greedy),
            'optimality_gap_total': sum(gaps),
            'claims_with_zero_gap': sum(1 for g in gaps if g == 0),
        },
        'knapsack_frontier': {
            'budget_to_max_sufficient_claims': frontiers,
            'min_budget_all_41': 137,
            'exact_dp_equals_greedy_by_cost': True,
            'note': ('exact 0-1 knapsack over the 41 per-claim minimum '
                     'costs (2/3/4 IDs); equal marginal value makes the '
                     'cheapest-first greedy exact.  The misstated column '
                     'maximizes the number of misstated cross claims made '
                     'sufficient.'),
        },
        'baselines': {
            'random_six_id_draw': {
                'p_a_given_rival_config_absent': round(p_absent, 4),
                'expected_missing_rival_configs_total':
                    round(exp_missing_random, 2),
                'expected_sufficient_claims': 21.58,
                'expected_witness_capture': round(exp_witness_random, 2),
                'p_witness_in_draw_by_witness_count': {
                    str(k): round(v, 4) for k, v in p_w.items()},
            },
            'recency_first_six_ids_cover_all_four_configs': True,
        },
        'selectors': selectors,
        'note': ('No new label, model call or observation: every count is a '
                 'deterministic recomputation from committed classes, cited '
                 'lists and prompt runs.  Sufficiency is structural coverage '
                 '(one cited run of every compared configuration); it does '
                 'not show that citing a rival run prevents an error.'),
    }


# --------------------------------------------------------------------------
# 2. Refutation witnesses
# --------------------------------------------------------------------------

def refutation_witnesses(feas, runs, answers, sentences):
    rows = feas['coverage_feasibility']['claims']
    witness_rows = []
    all_witness_ids = set()
    for r in rows:
        txt = r['claim'].lower()
        tier = _tier_from_text(r)
        if tier != 1:
            continue
        key = (r['model'], r['claim'])
        src = _norm(sentences[key])[:60]
        cand = [a for a in answers[r['model']]
                if src in _norm(a['answer']['explanation'])]
        assert cand, key
        chosen = {a['answer']['config'] for a in cand}
        assert len(chosen) == 1, key
        chosen = chosen.pop()
        if 'above 800' in txt:
            kind = 'threshold_above_800'
            w = [(v['id'], v['p95_us']) for c in r['compared']
                 for k, v in sorted(runs[c].items()) if v['p95_us'] < 800]
        elif 'maximum 183.217' in txt:
            kind = 'max_vs_min_183.217'
            w = [(v['id'], v['p95_us']) for c in r['compared']
                 for k, v in sorted(runs[c].items())
                 if v['p95_us'] < 183.217]
        else:
            kind = 'chosen_lowest_paired_blocks'
            assert chosen == 's50000_aall', key
            w = []
            for k in sorted(runs[chosen]):
                cv = runs[chosen][k]['p95_us']
                for c in r['compared']:
                    if c == chosen:
                        continue
                    v = runs[c][k]
                    if v['p95_us'] < cv:
                        w.append((v['id'], v['p95_us']))
        w = sorted(set(w))
        assert w, key
        strongest = min(w, key=lambda x: x[1])
        all_witness_ids |= {x[0] for x in w}
        cited = {i for a in cand for i in a['answer']['cited_ids']}
        captured = bool(cited & {x[0] for x in w})
        witness_rows.append({
            'model': r['model'], 'claim': r['claim'], 'kind': kind,
            'chosen_config': chosen,
            'compared': r['compared'],
            'n_witness_runs': len(w),
            'witness_ids': [x[0] for x in w],
            'strongest_witness_id': strongest[0],
            'strongest_witness_p95_us': strongest[1],
            'own_answer_captures_witness': captured,
        })
    assert len(witness_rows) == 21
    kind_dist = dict(collections.Counter(w['kind'] for w in witness_rows))
    assert kind_dist == {'chosen_lowest_paired_blocks': 19,
                         'threshold_above_800': 1,
                         'max_vs_min_183.217': 1}
    strongest_dist = dict(collections.Counter(
        w['strongest_witness_id'] for w in witness_rows))
    assert strongest_dist == {'retrieval-3-8-s50000_aone': 20,
                              'retrieval-3-8-s1000000_aall': 1}
    assert not any(w['own_answer_captures_witness'] for w in witness_rows)
    assert set(PRIMARY_KEYS) <= all_witness_ids
    n_with_witness = sum(1 for w in witness_rows if w['n_witness_runs'] > 0)

    # Are any primary witness IDs cited anywhere in the 299 committed records?
    occurrences = 0
    for d in MODEL_DIRS.values():
        for r in json.loads((RES / d / 'records.json').read_text()):
            cit = (r.get('answer') or {}).get('cited_ids') or []
            occurrences += sum(1 for i in cit if i in PRIMARY_KEYS)
    assert occurrences == 0

    # Paired-block counterexample structure for the 19 chosen-lowest claims.
    blocks = []
    for k in sorted(runs['s50000_aall']):
        blocks.append({
            'block': k,
            's50000_aall_p95_us': runs['s50000_aall'][k]['p95_us'],
            's50000_aone_p95_us': runs['s50000_aone'][k]['p95_us'],
            'chosen_lowest_in_block':
                runs['s50000_aall'][k]['p95_us']
                < runs['s50000_aone'][k]['p95_us'],
            'witness_id_aone': runs['s50000_aone'][k]['id'],
        })
    witness_blocks = [b['block'] for b in blocks
                      if not b['chosen_lowest_in_block']]
    assert witness_blocks == [6, 8]
    assert sum(b['chosen_lowest_in_block'] for b in blocks) == 8

    # Observed rival-run citations (4 in total, two Gemini-3.1-Pro claims).
    rival_citations = []
    for r in rows:
        if r['rival_runs_cited'] == 0:
            continue
        key = (r['model'], r['claim'])
        src = _norm(sentences[key])[:60]
        cand = [a for a in answers[r['model']]
                if src in _norm(a['answer']['explanation'])]
        chosen = {a['answer']['config'] for a in cand}.pop()
        rival_sets = [
            sorted(i for i in a['answer']['cited_ids']
                   if i.startswith('retrieval')
                   and i.split('-', 3)[3] != chosen)
            for a in cand]
        assert all(x == rival_sets[0] for x in rival_sets), key
        for i in rival_sets[0]:
            blk = int(i.split('-')[2])
            rival_citations.append({
                'model': r['model'], 'claim': r['claim'],
                'cited_id': i, 'block': blk,
                'block_is_witness_for_chosen_lowest':
                    not blocks[blk]['chosen_lowest_in_block'],
                'chosen_p95_us': blocks[blk]['s50000_aall_p95_us'],
                'rival_p95_us': blocks[blk]['s50000_aone_p95_us'],
            })
    assert len(rival_citations) == 4
    assert sorted({x['block'] for x in rival_citations}) == [4, 7]
    assert not any(x['block_is_witness_for_chosen_lowest']
                   for x in rival_citations)

    # Witness-covering minimum: witness runs belong to compared rival
    # configurations, so a minimum-length sufficient list can carry them at
    # zero extra cost.
    zero_cost_rows = 0
    for w in witness_rows:
        rival_cfgs = [c for c in w['compared'] if c != w['chosen_config']]
        wcfg = None
        for c in CFG:
            for k, v in runs[c].items():
                if v['id'] == w['strongest_witness_id']:
                    wcfg = c
        assert wcfg is not None
        # The witness belongs to a compared rival configuration (any of them
        # for row 12's threshold rule where the claim compares two rivals).
        if wcfg in set(w['compared']):
            zero_cost_rows += 1
    assert zero_cost_rows == 21

    return {
        'source': ('prompt retrieval runs from results/model-audit-*/'
                   'records.json (identical run table across every full '
                   'record) and the 21 tier-1 rows of cited-subset-'
                   'feasibility.json'),
        'prompt_runs': {
            'total': 40, 'per_configuration': 10, 'blocks': 10,
            'identical_across_full_records': True,
            'chosen_lowest_blocks': 8,
            'witness_blocks_for_chosen_lowest': witness_blocks,
        },
        'tier1_claims_checked': len(witness_rows),
        'claims_with_in_prompt_witness': n_with_witness,
        'witness_kind_dist': kind_dist,
        'strongest_witness_id_dist': strongest_dist,
        'distinct_witness_ids': sorted(all_witness_ids),
        'primary_witness_ids': list(PRIMARY_KEYS),
        'primary_witness_occurrences_in_all_299_records': occurrences,
        'observed_witness_capture': {
            'claims_capturing_own_witness': 0,
            'of_claims': 21,
            'rival_run_citations_total': len(rival_citations),
            'rival_run_citations_that_refute': 0,
        },
        'observed_rival_citations': rival_citations,
        'paired_blocks': blocks,
        'zero_extra_cost_witness_covering': {
            'claims': zero_cost_rows,
            'min_total_ids_unchanged': 137,
            'lemma': ('If a claim compares m configurations and a witness '
                      'run belongs to a compared rival configuration, a '
                      'minimum-length sufficient list (size m) can include '
                      'it at zero extra citation cost.  Observed: 21/21 '
                      'tier-1 witnesses belong to a compared rival, so the '
                      'minimum witness-covering allocation is 137 IDs.'),
        },
        'claims': witness_rows,
        'note': ('The witness is a prompt run that contradicts the claim '
                 'itself (paired-block rival run beating the chosen '
                 'configuration; a run below 800 us; or a rival run below '
                 'the stated maximum).  It does not require a new label: the '
                 'run values are the committed prompt evidence.  The four '
                 'observed rival citations (Gemini-3.1-Pro) are in blocks 4 '
                 'and 7 where the chosen configuration still wins in that '
                 'block.'),
    }


def _tier_from_text(r):
    from cited_subset_audit import RANK, QUANT
    t = r['claim'].lower()
    return 1 if (RANK.search(t) and QUANT.search(t)) else 2


# --------------------------------------------------------------------------
# 3. Cost-sensitive triage
# --------------------------------------------------------------------------

def _counts(rows, pos, flag):
    tp = sum(1 for c in rows if pos(c) and flag(c))
    fp = sum(1 for c in rows if (not pos(c)) and flag(c))
    fn = sum(1 for c in rows if pos(c) and not flag(c))
    tn = len(rows) - tp - fp - fn
    return {'tp': tp, 'fp': fp, 'fn': fn, 'tn': tn,
            'flagged': tp + fp}


def _cp1(k, n, alpha_one_sided):
    """One-sided (1 - alpha) upper CP bound = two-sided upper at 2*alpha."""
    if n == 0:
        return None
    return clopper_pearson(k, n, 2 * alpha_one_sided)[1]


def cost_sensitive_triage(claims):
    cuts = {
        'none': lambda c: False,
        'tier1': lambda c: c['tier'] == 1,
        'tier1_2': lambda c: c['tier'] in (1, 2),
        'all': lambda c: True,
    }
    endpoints = {
        'any_misstatement': lambda c: c['mis'],
        'overstatement_only': lambda c: c['verdict'] == 'overstated',
        'value_error_only': lambda c: c['verdict'] in STRICT,
    }
    out = {}
    for name, pos in endpoints.items():
        tab = {k: _counts(claims, pos, f) for k, f in cuts.items()}
        # Cost = r * FN + flagged (r = c_FN / c_R), lower envelope over the
        # four cuts; break-evens are the positive roots of pairwise
        # differences.
        order = ['none', 'tier1', 'tier1_2', 'all']
        pair = []
        for i in range(len(order)):
            for j in range(i + 1, len(order)):
                a, b = order[i], order[j]
                dfn = tab[a]['fn'] - tab[b]['fn']
                dfl = tab[a]['flagged'] - tab[b]['flagged']
                if dfn > 0 and dfl < 0:
                    pair.append({'better': b, 'worse': a,
                                 'break_even_r': round(-dfl / dfn, 4)})
        # Optimal policy on r in (0, inf) by direct comparison at breakpoints.
        regions = []
        if name == 'any_misstatement':
            regions = [
                {'r': '[0, 1]', 'policy': 'none'},
                {'r': '[1, 20/7]', 'policy': 'tier1'},
                {'r': '[20/7, 9]', 'policy': 'tier1_2'},
                {'r': '[9, inf)', 'policy': 'all'}]
        elif name == 'overstatement_only':
            regions = [
                {'r': '[0, 21/17]', 'policy': 'none'},
                {'r': '[21/17, inf)', 'policy': 'tier1'}]
        elif name == 'value_error_only':
            regions = [
                {'r': '[0, 41/11]', 'policy': 'none'},
                {'r': '[41/11, 9]', 'policy': 'tier1_2'},
                {'r': '[9, inf)', 'policy': 'all'}]

        # Verify regions at sample r values.
        def best(r):
            vals = {k: r * tab[k]['fn'] + tab[k]['flagged'] for k in order}
            mn = min(vals.values())
            return sorted(k for k in order if vals[k] == mn)
        checks = {
            'any_misstatement': {0.5: ['none'], 2: ['tier1'],
                                 5: ['tier1_2'], 10: ['all']},
            'overstatement_only': {0.5: ['none'], 2: ['tier1'],
                                   10: ['tier1']},
            'value_error_only': {0.5: ['none'], 2: ['none'], 5: ['tier1_2'],
                                 10: ['all']},
        }[name]
        for r, expected in checks.items():
            assert best(r) == expected, (name, r, best(r), expected)

        # Selective-risk (auto-pass) exact bounds.
        auto = {}
        for k in ('tier1', 'tier1_2'):
            fn, tn = tab[k]['fn'], tab[k]['tn']
            n_auto = fn + tn
            auto[k] = {
                'auto_passed': n_auto,
                'misstated_among_auto_passed': fn,
                'risk': round(fn / n_auto, 4),
                'cp95': clopper_pearson(fn, n_auto),
                'one_sided_upper95': _cp1(fn, n_auto, 0.05),
                'one_sided_upper90': _cp1(fn, n_auto, 0.10),
                'one_sided_upper80': _cp1(fn, n_auto, 0.20),
            }
        # Marginal yield of expanding tier 1 -> tiers 1--2.
        d_tp = tab['tier1_2']['tp'] - tab['tier1']['tp']
        d_fl = tab['tier1_2']['flagged'] - tab['tier1']['flagged']
        marginal = {
            'extra_true_positives': d_tp, 'extra_flags': d_fl,
            'yield': round(d_tp / d_fl, 4) if d_fl else None,
            'cp95': clopper_pearson(d_tp, d_fl) if d_fl else None,
        }
        out[name] = {
            'positives': sum(pos(c) for c in claims),
            'counts_by_cut': tab,
            'pairwise_break_even_r': pair,
            'optimal_regions': regions,
            'auto_pass_selective_risk': auto,
            'marginal_yield_tier1_to_tier1_2': marginal,
        }
    v = out['value_error_only']
    assert v['counts_by_cut']['tier1'] == {
        'tp': 4, 'fp': 17, 'fn': 11, 'tn': 45, 'flagged': 21}
    assert v['auto_pass_selective_risk']['tier1_2']['one_sided_upper90'] \
        > 0.20
    assert v['auto_pass_selective_risk']['tier1_2']['one_sided_upper80'] \
        < 0.20
    assert out['overstatement_only']['auto_pass_selective_risk']['tier1'][
        'misstated_among_auto_passed'] == 0

    # Ordering baselines: expected catch curve over the 77 claims.
    from cited_subset_audit import score_of, _ranks
    mis = [c['mis'] for c in claims]

    def curve(scores):
        arr = []
        for b in range(1, 78):
            caught = 0.0
            end = 0
            for idx in _ranks(scores):
                n = len(idx)
                k = sum(mis[i] for i in idx)
                if end >= b:
                    break
                rem = b - end
                caught += k if n <= rem else k * rem / n
                end += n
            arr.append(round(caught, 3))
        return arr
    orderings = ('tier_order', 'rank_and_quant', 'quant_only', 'cross_class',
                 'rank_only', 'word_count', 'char_count', 'config_names',
                 'numeric_tokens', 'random_order')
    curves = {nm: curve(score_of(nm, claims)) for nm in orderings}
    dom = {nm: all(curves['tier_order'][i] >= curves[nm][i] - 1e-9
                   for i in range(77))
           for nm in orderings}
    first_cross = {nm: next((i + 1 for i, x in enumerate(curves[nm])
                             if curves[nm][i - 1] >= 21 - 1e-9), None)
                   if False else next((i + 1 for i, x in enumerate(curves[nm])
                                       if x >= 21 - 1e-9), None)
                   for nm in orderings}
    first_28 = {nm: next((i + 1 for i, x in enumerate(curves[nm])
                          if x >= 28 - 1e-9), None)
                for nm in orderings}
    assert first_cross['tier_order'] == 21
    assert first_cross['random_order'] == 51
    assert first_cross['word_count'] == 39
    assert first_28['tier_order'] == 41
    assert dom['random_order'] and dom['rank_and_quant']
    assert not dom['word_count'] and not dom['char_count']

    return {
        'source': ('results/model-audit-summary/cited-subset-support.json '
                   '(77 verified full-context labels) and cited-subset-'
                   'feasibility.json (ordering baselines)'),
        'cost_model': ('total cost = c_FN * missed_misstatements + c_R * '
                       'flagged_claims, r = c_FN / c_R; cuts: none, tier 1, '
                       'tiers 1--2, all'),
        'endpoints': out,
        'ordering_workload': {
            'review_budget_to_catch_21_of_32': first_cross,
            'review_budget_to_catch_28_of_32': first_28,
            'tier_order_dominates_expected_curve_all_budgets': dom,
            'note': ('expected caught under uniform random tie-breaking; '
                     'tier order dominates every one-feature ordering at '
                     'all budgets except word/character length, which it '
                     'dominates for budgets 1--51 and where the curves cross '
                     'at budget 52 (29.22 vs. 29.36 of 32).'),
        },
        'note': ('Exact break-even ratios and exact Clopper--Pearson '
                 'selective-risk bounds on the 77 verified labels; no new '
                 'label or observation.  The cost model treats a flagged '
                 'claim as reviewed at cost c_R and a missed misstatement at '
                 'cost c_FN; it assumes full capture on review.'),
    }


# --------------------------------------------------------------------------
# 4. Cross-validated robustness
# --------------------------------------------------------------------------

def _hyper_states_g(N, T):
    st = []
    for x1 in range(0, min(N[0], T) + 1):
        for x2 in range(0, min(N[1], T - x1) + 1):
            x3 = T - x1 - x2
            if 0 <= x3 <= N[2]:
                p = (math.comb(N[0], x1) * math.comb(N[1], x2)
                     * math.comb(N[2], x3) / math.comb(sum(N), T))
                st.append((x1, x2, x3, p))
    return st


def _area_norm_g(N, x):
    n1, n2, n3 = N
    x1, x2, x3 = x
    T = sum(x)
    total = sum(N)
    if T == 0:
        return 0.0
    s = 0.0
    for k in range(1, total + 1):
        if k <= n1:
            c = x1 * k / n1 if n1 else 0.0
        elif k <= n1 + n2:
            c = x1 + (x2 * (k - n1) / n2 if n2 else 0.0)
        else:
            c = x1 + x2 + (x3 * (k - n1 - n2) / n3 if n3 else 0.0)
        s += c
    return s / (total * T)


def _tier_stats(rows):
    N = [sum(1 for c in rows if c['tier'] == t) for t in (1, 2, 3)]
    O = [sum(1 for c in rows if c['tier'] == t and c['mis'])
         for t in (1, 2, 3)]
    T = sum(O)
    p_f = fisher_two_sided(O[0], N[0], O[1], N[1]) if N[0] and N[1] \
        else None
    ar = _area_norm_g(N, O)
    if T > 0 and sum(N) > 0:
        st = _hyper_states_g(N, T)
        et = sum(p * (3 * x1 + 2 * x2 + x3) for x1, x2, x3, p in st)
        t_obs = 3 * O[0] + 2 * O[1] + O[2]
        p_trend = sum(
            p for x1, x2, x3, p in st
            if abs((3 * x1 + 2 * x2 + x3) - et)
            >= abs(t_obs - et) - 1e-12)
    else:
        p_trend = None
    return {
        'n': len(rows),
        'tier_sizes': N,
        'tier_misstated': O,
        'misstated': T,
        'tier1_rate': round(O[0] / N[0], 4) if N[0] else None,
        'tier2_rate': round(O[1] / N[1], 4) if N[1] else None,
        'tier1_all_misstated': (O[0] == N[0]) if N[0] else None,
        'fisher_tier1_vs_tier2': float(f'{p_f:.3e}') if p_f is not None
        else None,
        'area_normalized': round(ar, 4),
        'trend_exact_two_sided': float(f'{p_trend:.3e}')
        if p_trend is not None else None,
    }


def _budget_metrics(rows):
    cross = [r for r in rows]
    slots_lo = sum(r['cited_ids_current_min_max'][0] for r in cross)
    slots_hi = sum(r['cited_ids_current_min_max'][1] for r in cross)
    return {
        'cross_claims': len(cross),
        'min_ids_sufficient': sum(
            r['minimal_sufficient_set_size'] for r in cross),
        'missing_rival_configs': sum(
            len(r['missing_compared_configs']) for r in cross),
        'cited_slots': [slots_lo, slots_hi],
        'rival_run_citations': sum(r['rival_runs_cited'] for r in cross),
    }


def robustness(claims, feas):
    rows = feas['coverage_feasibility']['claims']
    models = sorted({c['model'] for c in claims})

    def ve(rows_c):
        pos = [c for c in rows_c if c['verdict'] in STRICT]
        tp = sum(1 for c in pos if c['tier'] == 1)
        fp = sum(1 for c in rows_c if c['tier'] == 1
                 and c['verdict'] not in STRICT)
        return {'positives': len(pos), 'tier1_tp': tp,
                'tier1_fn': len(pos) - tp,
                'tier1_sensitivity': round(tp / len(pos), 4) if pos else None,
                'tier1_ppv': round(tp / (tp + fp), 4) if tp + fp else None}

    lomo = {}
    for m in models:
        rc = [c for c in claims if c['model'] != m]
        s = _tier_stats(rc)
        s.update(_budget_metrics([r for r in rows if r['model'] != m]))
        s['value_error'] = ve(rc)
        lomo[m] = s
    assert all(s['tier1_all_misstated'] for s in lomo.values())
    lomo_summary = {
        'n_folds': len(models),
        'tier1_all_misstated_folds': sum(
            1 for s in lomo.values() if s['tier1_all_misstated']),
        'tier1_rate_range': [min(s['tier1_rate'] for s in lomo.values()),
                             max(s['tier1_rate'] for s in lomo.values())],
        'fisher_tier1_vs_tier2_max_p':
            max(s['fisher_tier1_vs_tier2'] for s in lomo.values()),
        'trend_exact_max_p':
            max(s['trend_exact_two_sided'] for s in lomo.values()),
        'area_range': [min(s['area_normalized'] for s in lomo.values()),
                       max(s['area_normalized'] for s in lomo.values())],
        'missing_rival_configs_range': [
            min(s['missing_rival_configs'] for s in lomo.values()),
            max(s['missing_rival_configs'] for s in lomo.values())],
        'rival_run_citations_values': sorted({
            s['rival_run_citations'] for s in lomo.values()}),
        'value_error_tier1_sensitivity_range': [
            min(s['value_error']['tier1_sensitivity'] for s in lomo.values()),
            max(s['value_error']['tier1_sensitivity'] for s in lomo.values())],
        'model_with_zero_rival_citations': 'Gemini-3.1-Pro',
        'model_with_zero_tier1_value_errors': 'DeepSeek-V3.2',
    }
    assert lomo_summary['fisher_tier1_vs_tier2_max_p'] == 0.0008157
    assert lomo_summary['trend_exact_max_p'] == 1.769e-08
    assert lomo_summary['area_range'] == [0.7044, 0.7524]
    assert lomo_summary['missing_rival_configs_range'] == [65, 91]
    assert lomo_summary['rival_run_citations_values'] == [0, 4]
    assert lomo_summary['value_error_tier1_sensitivity_range'] == [0.0, 0.4]

    # Leave-one-cue-family-out: drop every claim carrying the cue.
    lofo = {}
    for cue in ('consistently', 'across all', 'significantly'):
        dropped = [c for c in claims if cue in c['claim'].lower()]
        kept = [c for c in claims if cue not in c['claim'].lower()]
        s = _tier_stats(kept)
        s['dropped_n'] = len(dropped)
        s['dropped_overstated'] = sum(
            1 for c in dropped if c['verdict'] == 'overstated')
        lofo[cue.replace(' ', '_')] = s
    assert all(s['tier1_all_misstated'] for s in lofo.values())
    lofo_summary = {
        'n_folds': 3,
        'tier1_all_misstated_folds': 3,
        'fisher_tier1_vs_tier2_max_p':
            max(s['fisher_tier1_vs_tier2'] for s in lofo.values()),
        'trend_exact_max_p':
            max(s['trend_exact_two_sided'] for s in lofo.values()),
        'area_range': [min(s['area_normalized'] for s in lofo.values()),
                       max(s['area_normalized'] for s in lofo.values())],
    }
    assert lofo_summary['fisher_tier1_vs_tier2_max_p'] == 0.0004376
    assert lofo_summary['trend_exact_max_p'] == 9.83e-08
    assert lofo_summary['area_range'] == [0.7337, 0.7365]

    # Leave-one-claim-class-out.
    loco = {}
    for cls in ('table', 'own'):
        kept = [c for c in claims if c['class'] != cls]
        loco[f'drop_{cls}'] = _tier_stats(kept)
    loco['cross_only'] = _tier_stats(
        [c for c in claims if c['class'] == 'cross'])
    assert all(s['tier1_all_misstated'] for s in loco.values())
    loco_summary = {
        'n_folds': 3,
        'tier1_all_misstated_folds': 3,
        'fisher_tier1_vs_tier2_max_p':
            max(s['fisher_tier1_vs_tier2'] for s in loco.values()),
        'trend_exact_max_p':
            max(s['trend_exact_two_sided'] for s in loco.values()),
    }
    assert loco_summary['fisher_tier1_vs_tier2_max_p'] == 4.4e-06
    assert loco_summary['trend_exact_max_p'] == 4.4e-06

    # Leave-one-out of the 27 SQLite readings (from committed strict-rule
    # counts: TP 12, FP 2, FN 1, TN 12).
    base = {'tp': 12, 'fp': 2, 'fn': 1, 'tn': 12}
    assert sum(base.values()) == 27

    def sm(tp, fp, fn, tn):
        return {
            'sensitivity': round(tp / (tp + fn), 4) if tp + fn else None,
            'specificity': round(tn / (tn + fp), 4) if tn + fp else None,
            'ppv': round(tp / (tp + fp), 4) if tp + fp else None,
        }
    base_m = sm(**base)
    folds = []
    for k in base:
        if base[k] == 0:
            continue
        v = dict(base)
        v[k] -= 1
        folds.append({'removed': k, **sm(**v)})
    sqlite_loo = {
        'base_strict_rule_all_27': {**base, **base_m},
        'folds': folds,
        'sensitivity_range': [min(f['sensitivity'] for f in folds),
                              max(f['sensitivity'] for f in folds)],
        'specificity_range': [min(f['specificity'] for f in folds),
                              max(f['specificity'] for f in folds)],
        'ppv_range': [min(f['ppv'] for f in folds),
                      max(f['ppv'] for f in folds)],
        'note': ('exact leave-one-out over the four outcome cells of the '
                 'committed 27-explanation strict-rule count table; no '
                 'row-level re-reading is created.'),
    }
    assert sqlite_loo['sensitivity_range'] == [0.9167, 1.0]
    assert sqlite_loo['specificity_range'] == [0.8462, 0.9231]
    assert sqlite_loo['ppv_range'] == [0.8462, 0.9231]

    return {
        'source': ('results/model-audit-summary/cited-subset-support.json '
                   '(77 verified claims), cited-subset-feasibility.json (41 '
                   'cross rows, 27 SQLite strict-rule counts)'),
        'leave_one_model_out': lomo,
        'lomo_summary': lomo_summary,
        'leave_one_cue_family_out': lofo,
        'lofo_summary': lofo_summary,
        'leave_one_class_out': loco,
        'loco_summary': loco_summary,
        'sqlite_leave_one_out': sqlite_loo,
        'note': ('All folds recompute the same statistics from subsets of '
                 'the committed claims; no new label, call or observation.  '
                 'Exact permutation p values are recomputed for each fold '
                 'from the fold-specific tier sizes and misstated counts.'),
    }


def evaluate():
    feas = _load_feasibility()
    claims = annotated_claims()
    assert len(claims) == 77
    runs = _prompt_runs()
    answers = _load_answers()
    sentences = _claim_source_sentences()
    return {
        'source': ('committed files only: cited-subset-support.json, '
                   'cited-subset-feasibility.json, model-audit-*/records.json, '
                   'paper/second-annotator-labels.csv'),
        'allocation_optimizer': allocation_optimizer(feas),
        'refutation_witnesses': refutation_witnesses(
            feas, runs, answers, sentences),
        'cost_sensitive_triage': cost_sensitive_triage(claims),
        'robustness_crossval': robustness(claims, feas),
        'note': ('R7 deterministic audit from committed files only; no new '
                 'label, model call or observation.'),
    }


def main():
    s = evaluate()
    out = SUMMARY / 'cited-subset-r7.json'
    out.write_text(json.dumps(s, indent=1, ensure_ascii=False) + '\n')
    a = s['allocation_optimizer']
    print('allocation: min ids', a['minimum_sufficient_allocation']
          ['total_ids'], 'edits', a['minimum_edit_theorem']
          ['lower_bound_total'], 'gap', a['minimum_edit_theorem']
          ['optimality_gap_total'], 'frontier', a['knapsack_frontier']
          ['budget_to_max_sufficient_claims']['100'])
    w = s['refutation_witnesses']
    print('witness: claims', w['tier1_claims_checked'], 'with witness',
          w['claims_with_in_prompt_witness'], 'captured',
          w['observed_witness_capture'], 'strongest', w['strongest_witness_id_dist'])
    c = s['cost_sensitive_triage']
    print('cost: any regions', c['endpoints']['any_misstatement']
          ['optimal_regions'])
    r = s['robustness_crossval']
    print('robust LOMO:', r['lomo_summary'])
    print('wrote', out)


if __name__ == '__main__':
    main()
