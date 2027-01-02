#!/usr/bin/env python3
"""Coverage feasibility of the 41 cited-subset mismatches, triage ordering
baselines and a database-domain probe of the tier-1 rule.

This script answers three reviewer questions from committed files only (no
new label, model call or observation):

1. *Coverage feasibility* (the 41 cross-configuration claims of
   ``cited-subset-support.json``).  For each claim we join the audited claim
   (``claim-audit.json`` / ``second-annotator-labels.csv`` source sentence) to
   its answer record (``model-audit-*/records.json``) and ask whether a
   citation-sufficient set was available in the prompt and allowed by the
   six-ID cap.  A sufficient set is defined exactly as in
   ``cited_subset_support.py``: at least one cited retrieval run of every
   configuration the claim compares (the chosen configuration plus each
   compared rival).  We report (i) the runs available per configuration in
   the prompt, (ii) the smallest sufficient set and whether it fits the cap,
   (iii) how many extra IDs padding the answer's existing citation list would
   need, and (iv) whether those extra IDs were present in the prompt.

2. *Triage ordering baselines and complexity by tier.*  The tier-1 rule of
   ``cited_subset_tiers.py`` (cross claim with a comparative predicate and a
   universal/regularity/significance qualifier) is compared with cheap
   deterministic orderings of the same 77 claims -- claim length, character
   length, numeric-token count, configuration mentions, comparative predicate
   only, qualifier only, the cross class itself and random order -- at the
   same flag budgets (21 and 41) and by normalized catch--workload area
   (exact expectation under uniform random tie-breaking inside equal-score
   groups, so the tier ordering reproduces 0.7332).  We also report claim
   length and numeric density by tier, because a longer or more numeric
   claim is a plausible confound for "harder claim type".

3. *Database-domain probe of the tier-1 rule* on the 27 SQLite explanations
   whose readings are committed in ``results/domain-sqlite/
   explanations-read.csv``.  The same frozen regular expressions (no
   tuning on SQLite) flag an explanation when any sentence carries a
   comparative predicate and a qualifier; we compare the flag with the
   recorded explanation-level reading (``reading_issue != 'none found'`` =
   misstated).  These are explanation-level readings (author-verified; one
   blind non-author agreed on misstatement in 26/27), not claim-level blind
   labels, and the probe is small (n = 27) and cross-sectional: it is a
   transfer check, not a second validation.

Output: results/model-audit-summary/cited-subset-feasibility.json

    python3 cited_subset_feasibility.py
"""
import collections
import csv
import json
import math
import re
from pathlib import Path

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
MISSTATED = {'overstated', 'wrong', 'wrong unit', 'wrong attribution'}

# Same frozen vocabulary as cited_subset_tiers.py (chosen on the kernel claim
# texts, not on the verdicts).
RANK = re.compile(
    r'\b(lowest|highest|lower|higher|better|worse|outperform\w*|'
    r'exceed\w*|above|below|superior|inferior)\b')
QUANT = re.compile(
    r'(consistently|across all|all other|all four|any other|any s\d|'
    r'significantly|in all|every)')
# Sensitivity variant that only adds the SQLite wording (no removal/change of
# the base qualifiers); reported alongside the frozen rule, never in place of
# it.
QUANT_WIDE = re.compile(
    r'(consistently|across all|all other|all four|any other|any s\d|'
    r'significantly|in all|every|across multiple|among all|across both|'
    r'all configs)')
SENT_SPLIT = re.compile(r'(?<=[.!?])\s+')


def norm(s):
    return re.sub(r'\s+', ' ', s.replace('\u2018', "'")
                  .replace('\u2019', "'")).strip()


def wilson(k, n):
    z = 1.959964
    if n == 0:
        return [None, None]
    ph = k / n
    den = 1 + z * z / n
    cen = (ph + z * z / (2 * n)) / den
    half = z * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / den
    return [round(max(0.0, cen - half), 4), round(min(1.0, cen + half), 4)]


def _load_answers():
    answers = {}
    for model, d in MODEL_DIRS.items():
        recs = json.loads((RES / d / 'records.json').read_text())
        answers[model] = [
            r for r in recs
            if r.get('variant') == 'full' and isinstance(r.get('answer'), dict)]
    return answers


def _claim_source_sentences():
    rows = list(csv.DictReader(
        open(REPO / 'paper' / 'second-annotator-labels.csv')))
    out = {}
    for r in rows:
        if r['variant'] != 'full':
            continue
        key = (r['model'], r['claim'])
        if key in out:
            assert out[key] == r['source_sentence'], key
        out[key] = r['source_sentence']
    return out


def coverage_feasibility(support, answers, sentences):
    cross = [c for c in support['claims'] if c['class'] == 'cross']
    assert len(cross) == 41
    rows = []
    prompt_shapes = collections.Counter()
    for c in cross:
        key = (c['model'], c['claim'])
        src = norm(sentences[key])[:60]
        cand = [a for a in answers[c['model']]
                if src in norm(a['answer']['explanation'])]
        assert cand, key
        compared = list(c['compared'])
        chosen_cfgs = {a['answer']['config'] for a in cand}
        assert len(chosen_cfgs) == 1, key
        chosen = chosen_cfgs.pop()
        metrics = set()
        example = None
        cited_lens = set()
        pad_fits = []
        comp = set()
        for a in cand:
            an = a['answer']
            cited = an['cited_ids']
            ids = a['input_evidence_ids']
            ev = collections.Counter(
                i.split('-', 3)[3] for i in ids if i.startswith('retrieval'))
            prompt_shapes[tuple(sorted(ev.items()))] += 1
            cited_cfg = {i.split('-', 3)[3] for i in cited
                         if i.startswith('retrieval')}
            missing = [x for x in compared if x not in cited_cfg]
            need = sorted(set(compared) | {chosen})
            min_size = len(need)
            avail_ok = all(ev[x] > 0 for x in need)
            metrics.add((tuple(missing), min_size, avail_ok))
            cited_lens.add(len(cited))
            pad_fits.append(len(cited) + len(missing) <= CAP)
            comp.add((sum(1 for i in cited
                          if i.startswith('retrieval')
                          and i.split('-', 3)[3] == chosen),
                      sum(1 for i in cited
                          if i.startswith('retrieval')
                          and i.split('-', 3)[3] != chosen),
                      sum(1 for i in cited if i == 'training-table')))
            if example is None:
                ex = []
                for cfg in need:
                    pick = next((i for i in cited
                                 if i.startswith('retrieval')
                                 and i.split('-', 3)[3] == cfg), None)
                    if pick is None:
                        pick = next(i for i in ids
                                    if i.startswith('retrieval')
                                    and i.split('-', 3)[3] == cfg)
                    assert pick in ids
                    ex.append(pick)
                example = sorted(ex)
        assert len(metrics) == 1, (key, metrics)
        missing, min_size, avail_ok = metrics.pop()
        # the audited answer's own citation composition: identical across
        # seeds except for the number of chosen runs on Llama-3.3-70B, where
        # rival/table counts agree; assert the no-rival/any-rival property.
        rival_counts = {x[1] for x in comp}
        rows.append({
            'model': c['model'],
            'claim': c['claim'],
            'verdict': c['verdict'],
            'compared': sorted(compared),
            'missing_compared_configs': sorted(missing),
            'minimal_sufficient_set_size': min_size,
            'minimal_sufficient_ids': example,
            'within_cap': min_size <= CAP,
            'all_needed_configs_in_prompt': avail_ok,
            'cited_ids_current_min_max': [min(cited_lens), max(cited_lens)],
            'additional_ids_to_pad': len(missing),
            'padding_fits_cap': any(pad_fits),
            'rival_runs_cited': max(rival_counts),
        })
    sizes = collections.Counter(r['minimal_sufficient_set_size'] for r in rows)
    missing_dist = collections.Counter(
        len(r['missing_compared_configs']) for r in rows)
    compared_dist = collections.Counter(len(r['compared']) for r in rows)
    pad_dist = collections.Counter(r['additional_ids_to_pad'] for r in rows)
    cited_len_ranges = collections.Counter(
        f"{r['cited_ids_current_min_max'][0]}" if r['cited_ids_current_min_max'][0]
        == r['cited_ids_current_min_max'][1]
        else f"{r['cited_ids_current_min_max'][0]}-{r['cited_ids_current_min_max'][1]}"
        for r in rows)
    answers_by_shape = collections.Counter()
    for k, v in prompt_shapes.items():
        answers_by_shape[tuple(sorted(k))] += v
    shapes = [{'per_config_runs': dict(k), 'answers': v}
              for k, v in sorted(answers_by_shape.items())]
    out = {
        'n_cross_claims': len(rows),
        'cap': CAP,
        'prompt_shape_counts': shapes,
        'answers_checked': sum(answers_by_shape.values()),
        'answers_with_10_runs_per_config': sum(
            v for k, v in answers_by_shape.items()
            if k == tuple(sorted((c, 10) for c in CFG))),
        'claims_with_10_runs_per_config': sum(
            1 for r in rows if r['all_needed_configs_in_prompt']),
        'cited_length_range_dist': {k: v for k, v in
                                    sorted(cited_len_ranges.items())}, 
        'compared_size_dist': {str(k): v for k, v in sorted(compared_dist.items())},
        'missing_config_count_dist': {str(k): v for k, v in sorted(missing_dist.items())},
        'total_missing_configs': sum(len(r['missing_compared_configs']) for r in rows),
        'minimal_sufficient_set_size_dist': {str(k): v for k, v in sorted(sizes.items())},
        'all_minimal_sets_within_cap': sum(r['within_cap'] for r in rows),
        'all_needed_configs_in_prompt': sum(
            r['all_needed_configs_in_prompt'] for r in rows),
        'padding_fits_cap': sum(r['padding_fits_cap'] for r in rows),
        'additional_ids_to_pad_dist': {str(k): v for k, v in sorted(pad_dist.items())},
        'total_additional_ids_to_pad': sum(
            r['additional_ids_to_pad'] for r in rows),
        'claims_citing_no_rival_run': sum(r['rival_runs_cited'] == 0 for r in rows),
        'claims_citing_any_rival_run': sum(r['rival_runs_cited'] > 0 for r in rows),
        'claims': rows,
        'note': ('Sufficiency is the structural coverage definition of the paper (one cited '
                 'retrieval run of every compared configuration); it does not say that a '
                 'cited run makes the claim true, nor that citing rivals would have prevented '
                 'the error. The table shows only that the frozen prompt contained 10 runs of '
                 'every configuration and that a sufficient set of at most 4 IDs existed '
                 'inside the six-ID cap for every one of the 41 cross claims; appending the '
                 'missing rivals to the cited list as written would exceed the cap, so the '
                 'omission would have to be a reallocation (replace some chosen-configuration '
                 'runs), not an addition.'),
    }
    assert out['all_needed_configs_in_prompt'] == 41
    assert out['all_minimal_sets_within_cap'] == 41
    assert out['padding_fits_cap'] == 0
    assert max(sizes) <= CAP
    return out


def triage_baselines(support):
    claims = list(support['claims'])
    assert len(claims) == 77
    tiers_json = json.loads((SUMMARY / 'cited-subset-tiers.json').read_text())

    def tier_of(c):
        if c['class'] != 'cross':
            return 3
        t = c['claim'].lower()
        return 1 if (RANK.search(t) and QUANT.search(t)) else 2

    for c in claims:
        c['_tier'] = tier_of(c)
    assert collections.Counter(c['_tier'] for c in claims) == {1: 21, 2: 20, 3: 36}
    for tr in (1, 2, 3):
        sub = [c for c in claims if c['_tier'] == tr]
        assert dict(collections.Counter(c['verdict'] for c in sub)) == \
            tiers_json['verdicts_by_tier_verified'][f'tier{tr}']
    mis = [c['verdict'] in MISSTATED for c in claims]
    total_mis = sum(mis)
    assert total_mis == 32

    def feats(c):
        t = c['claim']
        return {
            'words': len(t.split()),
            'chars': len(t),
            'numeric_tokens': len(re.findall(r'\d+(?:\.\d+)?', t)),
            'config_names': sum(1 for x in CFG if x in t.lower()),
        }

    complexity = {}
    for tr in (1, 2, 3):
        sub = [c for c in claims if c['_tier'] == tr]
        fs = [feats(c) for c in sub]
        def med(vals):
            v = sorted(vals)
            n = len(v)
            return v[n // 2] if n % 2 else round((v[n // 2 - 1] + v[n // 2]) / 2, 1)
        complexity[f'tier{tr}'] = {
            'n': len(sub),
            'misstated': sum(c['verdict'] in MISSTATED for c in sub),
            'words_mean': round(sum(f['words'] for f in fs) / len(fs), 2),
            'words_median': med([f['words'] for f in fs]),
            'chars_mean': round(sum(f['chars'] for f in fs) / len(fs), 1),
            'numeric_tokens_mean': round(
                sum(f['numeric_tokens'] for f in fs) / len(fs), 2),
            'numeric_tokens_median': med([f['numeric_tokens'] for f in fs]),
            'config_names_mean': round(
                sum(f['config_names'] for f in fs) / len(fs), 2),
        }

    def score_order(name):
        if name == 'tier_order':
            return [4 - c['_tier'] for c in claims]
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
            return [feats(c)['words'] for c in claims]
        if name == 'char_count':
            return [feats(c)['chars'] for c in claims]
        if name == 'numeric_tokens':
            return [feats(c)['numeric_tokens'] for c in claims]
        if name == 'config_names':
            return [feats(c)['config_names'] for c in claims]
        if name == 'random_order':
            return [0 for _ in claims]
        raise KeyError(name)

    def expected_curve(scores):
        """Exact expectation over uniform random tie-breaking inside equal
        score groups, higher score first.  Returns (area_norm, caught@21,
        caught@41) where caught@k is expected catches after k checks."""
        groups = collections.defaultdict(list)
        for i, s in enumerate(scores):
            groups[s].append(i)
        order = sorted(groups, reverse=True)
        area = 0.0
        cum = 0
        caught_at = {21: 0.0, 41: 0.0}
        end = 0
        for s in order:
            idx = groups[s]
            n = len(idx)
            k = sum(mis[i] for i in idx)
            area += n * cum + k * (n + 1) / 2.0
            for budget in (21, 41):
                if end >= budget:
                    continue
                rem = budget - end
                if n <= rem:
                    caught_at[budget] += k
                else:
                    caught_at[budget] += k * rem / n
            cum += k
            end += n
        assert end == 77
        return round(area / (77 * 32), 4), round(caught_at[21], 2), round(caught_at[41], 2)

    baseline_out = {}
    for name in ('tier_order', 'cross_class', 'rank_and_quant', 'rank_only',
                 'quant_only', 'word_count', 'char_count', 'numeric_tokens',
                 'config_names', 'random_order'):
        area, c21, c41 = expected_curve(score_order(name))
        f21 = sum(1 for s in score_order(name) if s >= 1) if name in (
            'rank_and_quant', 'rank_only', 'quant_only', 'cross_class') else None
        baseline_out[name] = {
            'binary_flags': f21,
            'normalized_area_expected': area,
            'caught_at_21_expected': c21,
            'caught_at_41_expected': c41,
            'precision_at_21': round(c21 / 21, 4),
            'recall_at_21': round(c21 / 32, 4),
            'flags_per_catch_at_21': round(21 / c21, 3) if c21 else None,
            'precision_at_41': round(c41 / 41, 4),
            'recall_at_41': round(c41 / 32, 4),
            'flags_per_catch_at_41': round(41 / c41, 3) if c41 else None,
        }
    # sanity: the tier ordering reproduces the R4 workload-catch area.
    assert baseline_out['tier_order']['normalized_area_expected'] == 0.7332
    assert baseline_out['tier_order']['caught_at_21_expected'] == 21.0
    assert baseline_out['tier_order']['caught_at_41_expected'] == 28.0
    return {
        'complexity_by_tier': complexity,
        'orderings': baseline_out,
        'note': ('Each ordering ranks the same 77 claims by one deterministic text '
                 'feature, higher first; catches are exact expectations over uniform '
                 'random tie-breaking inside equal-score groups. The tier ordering is '
                 'tier 1, then tier 2, then tier 3. Random order reproduces the expected '
                 '32k/77 catches; flag-all has area 1.00 by definition. Length and '
                 'numeric-token counts are not tuned; they test whether the tier rule '
                 'merely orders claims by verbosity or numeric density.'),
    }


def sqlite_probe():
    path = RES / 'domain-sqlite' / 'explanations-read.csv'
    rows = list(csv.DictReader(open(path)))
    assert len(rows) == 27

    def flag(text, quant):
        sents = SENT_SPLIT.split(text.lower())
        return any(RANK.search(s) and quant.search(s) for s in sents)

    def confusion(sub, quant):
        tp = sum(r['_hit'] and r['_mis'] for r in sub)
        fp = sum(r['_hit'] and not r['_mis'] for r in sub)
        fn = sum(not r['_hit'] and r['_mis'] for r in sub)
        tn = sum(not r['_hit'] and not r['_mis'] for r in sub)
        out = {
            'n': len(sub), 'tp': tp, 'fp': fp, 'fn': fn, 'tn': tn,
            'sensitivity': round(tp / (tp + fn), 4) if tp + fn else None,
            'sensitivity_wilson95': wilson(tp, tp + fn),
            'specificity': round(tn / (tn + fp), 4) if tn + fp else None,
            'specificity_wilson95': wilson(tn, tn + fp),
            'ppv': round(tp / (tp + fp), 4) if tp + fp else None,
            'accuracy': round((tp + tn) / len(sub), 4),
            'flagged': tp + fp,
        }
        return out

    for r in rows:
        r['_mis'] = r['reading_issue'] != 'none found'
        r['_follow'] = r['config'] == 'sync_normal_wal'
        r['_hit'] = flag(r['explanation'], QUANT)
        r['_hit_wide'] = flag(r['explanation'], QUANT_WIDE)
    follow = [r for r in rows if r['_follow']]
    table_keep = [r for r in rows if not r['_follow']]
    assert len(follow) == 21 and len(table_keep) == 6
    assert sum(r['_mis'] for r in rows) == 13
    assert sum(r['_mis'] for r in follow) == 13
    assert sum(r['_mis'] for r in table_keep) == 0

    strict_all = confusion(rows, QUANT)
    strict_follow = confusion(follow, QUANT)
    strict_keep = confusion(table_keep, QUANT)
    assert (strict_all['tp'], strict_all['fp'], strict_all['fn'],
            strict_all['tn']) == (12, 2, 1, 12)
    # wide variant
    for r in rows:
        r['_hit'] = r['_hit_wide']
    wide_all = confusion(rows, QUANT_WIDE)
    wide_follow = confusion(follow, QUANT_WIDE)
    assert (wide_all['tp'], wide_all['fp'], wide_all['fn'],
            wide_all['tn']) == (13, 7, 0, 7)
    # restore strict flags for the disagreement list
    for r in rows:
        r['_hit'] = flag(r['explanation'], QUANT)
    disagreements = []
    for r in rows:
        if r['_hit'] and not r['_mis']:
            disagreements.append({
                'kind': 'false_positive', 'model': r['model'],
                'seed': r['seed'], 'config': r['config'],
                'reading_issue': r['reading_issue'],
                'reading_note': r['reading_note']})
        if not r['_hit'] and r['_mis']:
            disagreements.append({
                'kind': 'false_negative', 'model': r['model'],
                'seed': r['seed'], 'config': r['config'],
                'reading_issue': r['reading_issue'],
                'reading_note': r['reading_note']})
    return {
        'source': 'results/domain-sqlite/explanations-read.csv (27 explanations; '
                  'reading_issue != none found = misstated; explanation-level reading)',
        'rule': 'same frozen tier-1 sentence rule as cited_subset_tiers.py '
                '(comparative predicate AND universal/regularity/significance '
                'qualifier, sentence-level; no tuning on SQLite)',
        'n_explanations': len(rows),
        'n_misstated': sum(r['_mis'] for r in rows),
        'run_following_21': {
            'n': len(follow), 'misstated': sum(r['_mis'] for r in follow)},
        'table_keeping_6': {
            'n': len(table_keep), 'misstated': sum(r['_mis'] for r in table_keep)},
        'strict_rule': {
            'all_27': strict_all,
            'run_following_21': strict_follow,
            'table_keeping_6': strict_keep,
        },
        'wide_rule_sensitivity': {
            'rule': 'base qualifiers plus "across multiple", "among all", '
                    '"across both", "all configs"',
            'all_27': wide_all,
            'run_following_21': wide_follow,
        },
        'strict_disagreements': disagreements,
        'note': ('The SQLite readings are explanation-level author-verified '
                 'readings (one blind non-author annotator agreed with the author '
                 'reading on whether an explanation misstates in 26/27; Appendix '
                 'L/C), not claim-level blind labels; "misstated" maps any reading '
                 'issue to 1, so a table misreport without an overstatement counts '
                 'as misstated. The frozen rule was fixed on the kernel claims and '
                 'applied here unchanged; the wide qualifier set is a sensitivity '
                 'variant that changes only the vocabulary. The probe is small '
                 '(n=27, one second domain, one workload) and is a transfer check, '
                 'not a second validation. Both strict false positives are hedged '
                 'or qualified statements that the reader passed; the strict false '
                 'negative is a training-table misreport phrased "across both '
                 'training and retrieval evidence".'),
    }


def evaluate():
    support = json.loads((SUMMARY / 'cited-subset-support.json').read_text())
    answers = _load_answers()
    sentences = _claim_source_sentences()
    feas = coverage_feasibility(support, answers, sentences)
    tri = triage_baselines(support)
    sq = sqlite_probe()
    return {
        'source': ('results/model-audit-summary/cited-subset-support.json; '
                   'results/model-audit-*/records.json (variant=full); '
                   'paper/second-annotator-labels.csv; '
                   'results/domain-sqlite/explanations-read.csv'),
        'coverage_feasibility': feas,
        'triage_baselines': tri,
        'sqlite_cross_domain_probe': sq,
        'note': ('No new label, model call or observation. All counts are '
                 'deterministic recomputations or exact expectations from '
                 'committed files.'),
    }


def main():
    s = evaluate()
    out = SUMMARY / 'cited-subset-feasibility.json'
    out.write_text(json.dumps(s, indent=1, ensure_ascii=False) + '\n')
    f = s['coverage_feasibility']
    print('coverage feasibility: n=', f['n_cross_claims'],
          'within cap=', f['all_minimal_sets_within_cap'],
          'min set sizes=', f['minimal_sufficient_set_size_dist'],
          'pad fits=', f['padding_fits_cap'])
    t = s['triage_baselines']['orderings']
    print('tier order area/caught21:', t['tier_order']['normalized_area_expected'],
          t['tier_order']['caught_at_21_expected'])
    for k in ('word_count', 'numeric_tokens', 'cross_class', 'rank_and_quant'):
        print(' ', k, t[k]['normalized_area_expected'], t[k]['caught_at_21_expected'])
    q = s['sqlite_cross_domain_probe']
    print('sqlite strict:', q['strict_rule']['all_27'])
    print('wrote', out)


if __name__ == '__main__':
    main()
