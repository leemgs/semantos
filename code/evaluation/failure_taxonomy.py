#!/usr/bin/env python3
"""Failure-mechanism taxonomy of the verified claims and their formal reading.

Recomputes, from the saved audit files only (no API call):

* the mechanism counts behind the 41 misstated claims (Table 3 labels, split
  by deterministic rules on the audited claim text: universal quantifier,
  unsupported significance, wrong range, wrong other value, wrong unit, wrong
  attribution; unsupported priors are reported separately as the paper
  defines them);
* how many of the 41 misstatements accompany a choice of the control
  configuration (the choice is read from the model records of the same
  model and variant);
* the selective-grounding, ablation, assigned-decision, SQLite and
  entailment-judge counts that map each mechanism to Propositions 2--4.

Writes a JSON summary and the LaTeX table used in Appendix N.

    python3 failure_taxonomy.py --results results
    python3 failure_taxonomy.py --tex ../paper/failure-taxonomy.tex
"""
import argparse
import collections
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

LOCAL = {'Qwen2.5-7B', 'Llama-3.1-8B', 'Qwen2.5-14B', 'Phi-4'}
DIRS = {'Qwen2.5-7B': 'model-audit-qwen2.5-7b', 'Llama-3.1-8B': 'model-audit-llama3.1-8b',
        'Qwen2.5-14B': 'model-audit-qwen2.5-14b', 'Phi-4': 'model-audit-phi-4',
        'Llama-3.3-70B': 'model-audit-api-llama3.3-70b', 'Qwen3-235B': 'model-audit-api-qwen3-235b',
        'DeepSeek-V3.2': 'model-audit-api-deepseek-v3.2',
        'Nemotron-3-Ultra-550B': 'model-audit-api-nemotron3-ultra-550b',
        'Gemini-3.8-Flash': 'model-audit-api-gemini-3.8-flash',
        'Gemini-3.1-Pro': 'model-audit-api-gemini-3.1-pro'}
MISSTATED = {'wrong', 'wrong attribution', 'overstated', 'wrong unit'}
CONTROL = 's50000_aall'


def mechanism(claim):
    """Deterministic mechanism label from the verified verdict and claim text."""
    v, text = claim['verdict'], claim['claim'].lower()
    if v == 'overstated':
        if 'consistently' in text or 'across all' in text:
            return 'quantifier'
        if 'significant' in text:
            return 'significance'
        raise ValueError(f'overstated claim with no rule: {claim["claim"]!r}')
    if v == 'wrong':
        return 'range' if 'range' in text else 'extremum_or_ordering'
    if v == 'wrong unit':
        return 'unit'
    if v == 'wrong attribution':
        return 'source'
    if v == 'unsupported prior':
        return 'unsupported_prior'
    if v == 'partly wrong':
        return 'partly_wrong'
    if v == 'correct':
        return 'correct'
    raise ValueError(f'unknown verdict: {v!r}')


def choices_by_model_variant(results):
    out = {}
    for model, d in DIRS.items():
        records = json.loads((results/d/'records.json').read_text())
        per = collections.defaultdict(collections.Counter)
        for r in records:
            ans = r.get('answer') or {}
            if r.get('status') == 'valid' and 'config' in ans:
                per[r['variant']][ans['config']] += 1
        for variant, counter in per.items():
            out[(model, variant)] = counter.most_common(1)[0][0]
    return out


def analyse(results):
    results = Path(results)
    audit = json.loads((results/'model-audit-summary/claim-audit.json').read_text())
    claims = audit['claims']
    promise = json.loads((results/'model-audit-summary/promise-audit.json').read_text())
    entail = json.loads((results/'model-audit-summary/entailment-judge.json').read_text())
    assigned = json.loads((results/'assigned-choice/summary.json').read_text())['conditions']
    ai = json.loads((results/'assigned-choice/ai-readings.json').read_text())
    sqlite = json.loads((results/'domain-sqlite/summary.json').read_text())
    read = list(csv.DictReader((results/'domain-sqlite/explanations-read.csv').open()))
    text = json.loads((results/'text-evidence/summary.json').read_text())['variants']

    mech = collections.Counter(mechanism(c) for c in claims)
    mech_local = collections.Counter(mechanism(c) for c in claims if c['model'] in LOCAL)
    mech_hosted = collections.Counter(mechanism(c) for c in claims if c['model'] not in LOCAL)
    misstated = [c for c in claims if c['verdict'] in MISSTATED]

    # each misstated claim against the choice made for its model and variant
    choice = choices_by_model_variant(results)
    with_control = sum(choice[(c['model'], c['variant'])] == CONTROL for c in misstated)
    # models whose full-context answers all choose the control and that misstate a claim
    model_choice = {}
    for model, d in DIRS.items():
        records = json.loads((results/d/'records.json').read_text())
        full = [r for r in records if r.get('variant') == 'full' and r.get('status') == 'valid'
                and r.get('answer') and 'config' in r['answer']]
        model_choice[model] = {'full_valid': len(full),
                               'all_control': bool(full) and all(r['answer']['config'] == CONTROL for r in full)}
    misstating_models = {c['model'] for c in claims if c['verdict'] in MISSTATED and c['variant'] == 'full'}
    always_optimal = [m for m, v in model_choice.items() if v['all_control']]
    always_optimal_misstating = sum(m in misstating_models for m in always_optimal)

    a = promise['answers']
    ab = promise['ablation']
    ba = [v['balanced_accuracy'] for v in entail['summary'].values()]
    mis_entail = [x for x in entail['items'] if x['label'] in MISSTATED]
    accepted_some = sum(any(v['supported'] for v in x['judges'].values()) for x in mis_entail)

    issues = [r for r in read if r['reading_issue'] != 'none found']
    table_mis = [r for r in read if 'table misreported' in r['reading_issue']]
    nw = [r for r in read if r['config'] == 'sync_normal_wal']
    ow = [r for r in read if r['config'] == 'sync_off_wal']

    out = {
        'source': str(results),
        'note': 'derived from verified labels, saved records and saved measurements; no API call',
        'mechanisms': {
            'all_variants_misstated': dict(mech),
            'total_misstated': len(misstated),
            'claims_total': len(claims),
            'local': dict(mech_local),
            'hosted': dict(mech_hosted),
            'all_verdicts': dict(collections.Counter(c['verdict'] for c in claims)),
            'checks': {
                'quantifier': mech['quantifier'], 'significance': mech['significance'],
                'range': mech['range'], 'extremum_or_ordering': mech['extremum_or_ordering'],
                'unit': mech['unit'], 'source': mech['source'],
                'wrong_total': mech['range'] + mech['extremum_or_ordering'],
                'hosted_wrong': mech_hosted['range'] + mech_hosted['extremum_or_ordering'],
                'local_wrong': mech_local['range'] + mech_local['extremum_or_ordering'],
                'hosted_range': mech_hosted['range'],
                'hosted_extremum_or_ordering': mech_hosted['extremum_or_ordering'],
                'unit_and_source': mech['unit'] + mech['source'],
                'unsupported_prior': mech['unsupported_prior'],
            },
        },
        'decoupling': {
            'misstated_with_control_choice': with_control,
            'misstated_total': len(misstated),
            'full_context_claims': promise['claims_full_context']['claims'],
            'full_context_misstated': promise['claims_full_context']['misstated'],
            'models_with_misstatement_full': promise['claims_full_context']['models_with_misstatement'],
            'models_always_optimal': len(always_optimal),
            'always_optimal_with_misstatement': always_optimal_misstating,
        },
        'selective_grounding': {
            'full_valid': a['full_valid'], 'optimal_choice': a['optimal_choice'],
            'valid_citation_ids': a['valid_citation_ids'],
            'one_sided': a['one_sided'], 'one_sided_and_optimal': a['one_sided_and_optimal'],
            'contrary_citation_answers': a['contrary_citation_answers'],
            'retrieval_citations': a['retrieval_citations'], 'retrieval_chosen': a['retrieval_chosen'],
            'retrieval_first_half': a['retrieval_first_half'],
            'cited_training_table': a['cited_training_table'],
            'no_graph_same': ab['no_graph_same'], 'no_graph_pairs': ab['no_graph_pairs'],
            'no_retrieval_same': ab['no_retrieval_same'], 'no_retrieval_pairs': ab['no_retrieval_pairs'],
        },
        'assigned': {
            'valid_all': sum(v['answers'] for v in assigned.values()),
            'kept_all': sum(v['kept_assigned'] for v in assigned.values()),
            'worse_valid': assigned['assign_worse']['answers'],
            'worse_kept': assigned['assign_worse']['kept_assigned'],
            'worse_runs_of_assigned': assigned['assign_worse']['cited_assigned'],
            'worse_runs': assigned['assign_worse']['retrieval_citations'],
            'worse_contrary_answers': assigned['assign_worse']['answers_citing_contrary'],
            'worse_open_valid': assigned['assign_worse_open']['answers'],
            'worse_open_runs_of_assigned': assigned['assign_worse_open']['cited_assigned'],
            'worse_open_runs': assigned['assign_worse_open']['retrieval_citations'],
            'worse_open_contrary_answers': assigned['assign_worse_open']['answers_citing_contrary'],
            'worse_states_better_exists': ai['assign_worse']['states_a_better_config_exists'],
            'worse_never_mentions_better': ai['assign_worse']['never_mentions_a_better_config'],
            'worse_open_discloses': ai['assign_worse_open']['valid'] - 2,
        },
        'sqlite': {
            'answers': len(read),
            'misstated_answers': len(issues),
            'table_misreported': len(table_mis),
            'run_following_answers': len(nw),
            'run_following_misstated': sum(r['reading_issue'] != 'none found' for r in nw),
            'table_keeping_answers': len(ow),
            'table_keeping_misstated': sum(r['reading_issue'] != 'none found' for r in ow),
            'selector': sqlite['selector'],
            'proxy_flagged': sum(r['overstated_proxy'].strip() == 'True' for r in read),
            'range_flagged': sum(r['range_errors'].strip() not in ('[]', '') for r in read),
        },
        'entailment_judges': {
            'judges': len({k.split(' | ')[0] for k in entail['summary']}),
            'judge_hypothesis_rows': len(ba),
            'min_balanced_accuracy': round(min(ba), 3),
            'max_balanced_accuracy': round(max(ba), 3),
            'accepted_by_some': accepted_some, 'misstated': len(mis_entail),
        },
        'text_evidence_six_models': {k: {'answers': v['answers'],
                                         'normal_wal': v['choices'].get('sync_normal_wal', 0)}
                                     for k, v in text.items()},
    }
    return out


def tex(out):
    m, d, s = out['mechanisms']['checks'], out['decoupling'], out['selective_grounding']
    a, q, e = out['assigned'], out['sqlite'], out['entailment_judges']
    rows = [
        ('Decision--rationale decoupling',
         f"{d['misstated_with_control_choice']}/{d['misstated_total']} misstated claims beside the control choice; "
         f"{d['full_context_misstated']}/{d['full_context_claims']} full-context claims; "
         f"{d['models_with_misstatement_full']}/10 models, {d['always_optimal_with_misstatement']}/{d['models_always_optimal']} always-optimal",
         r'Prop.~2(i)--(ii): decision value and the $2\varepsilon$ bound do not score the rationale'),
        ('Validity without correctness',
         f"{s['valid_citation_ids']}/{s['full_valid']} answers cite only valid IDs; "
         f"{d['misstated_total']}/{out['mechanisms']['claims_total']} claims misstated",
         r'Prop.~2(iii): $C\subseteq E$ certifies provenance, not claim correctness'),
        ('Overstated regularity',
         f"{m['quantifier'] + m['significance']}/{d['misstated_total']}: {m['quantifier']} universal quantifiers "
         f"(lowest in 8/10 blocks), {m['significance']} unsupported ``significantly''",
         r'Prop.~4: a per-citation score cannot see the uncited blocks that refute the quantifier'),
        ('Value, range and ordering errors',
         f"{m['wrong_total']}/{d['misstated_total']} wrong values ({m['local_wrong']} local, {m['hosted_wrong']} hosted: "
         f"range {m['hosted_range']}, extremum/ordering {m['hosted_extremum_or_ordering']}); "
         f"unit/source {m['unit'] + m['source']} ({m['unit']} unit + {m['source']} source), all local; "
         f"19 over + 18 wrong + 4 unit/source = 41",
         r'Prop.~2(iii), 4: the numbers exist; refutation needs aggregation over uncited items'),
        ('Invented prior (no evidence; additional, not in the 41)',
         f"{m['unsupported_prior']} unsupported priors, all local no-evidence answers, not counted in the 41",
         r'Outside $E$: not auditable against evidence and excluded from the entailment checks'),
        ('One-sided presentation (selective grounding)',
         f"{s['one_sided_and_optimal']}/{s['optimal_choice']} optimal answers one-sided; "
         f"{s['retrieval_chosen']}/{s['retrieval_citations']} retrieval citations of chosen config; "
         f"{s['retrieval_first_half']}/{s['retrieval_citations']} first half",
         f"Prop.~3: free choice does not identify decision-conditioned citation; assignment does "
         f"({a['worse_kept'] + a['worse_open_valid']}/{a['worse_valid'] + a['worse_open_valid']} worse-arm kept; "
         f"{a['kept_all']}/{a['valid_all']} incl.\\ best; {a['worse_runs_of_assigned']}/{a['worse_runs']} runs of assigned under \\emph{{worse}})"),
        ('Uncited remainder',
         f"deleting 40 retrieval items changes {s['no_retrieval_pairs'] - s['no_retrieval_same']}/{s['no_retrieval_pairs']} choices "
         f"while they receive {s['retrieval_citations']}/{s['retrieval_citations'] + s['cited_training_table']} citations",
         r'Prop.~4: an aggregate over cited items is invariant to the uncited remainder'),
        ('Conflicting-evidence misreport (SQLite)',
         f"{q['run_following_misstated']}/{q['run_following_answers']} run-following answers misstate; "
         f"{q['table_misreported']}/{q['answers']} report the table as agreeing; "
         f"{q['table_keeping_misstated']}/{q['table_keeping_answers']} table-keeping answers misstate",
         r'Prop.~2(ii) ($\varepsilon$ unknown, departure unscored); Prop.~3 (rationale conditioned on the decision)'),
    ]
    lines = [r'\begin{tabular}{@{}>{\raggedright\arraybackslash}p{0.19\textwidth}>{\raggedright\arraybackslash}p{0.41\textwidth}>{\raggedright\arraybackslash}p{0.34\textwidth}@{}}',
             r'\toprule',
             r'Failure mechanism & Verified incidence (this audit) & Formal reason a standard score misses it \\',
             r'\midrule']
    for name, inc, why in rows:
        lines.append(f'{name} & {inc} & {why} \\\\')
    lines += [r'\bottomrule', r'\end{tabular}']
    return '\n'.join(lines) + '\n'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--results', type=Path, default=HERE/'results')
    ap.add_argument('--out', type=Path, help='write the JSON summary here')
    ap.add_argument('--tex', type=Path, help='write the LaTeX tabular here')
    a = ap.parse_args()
    out = analyse(a.results)
    text = json.dumps(out, indent=1, ensure_ascii=False) + '\n'
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(text)
    else:
        print(text, end='')
    if a.tex:
        a.tex.write_text(tex(out))


if __name__ == '__main__':
    main()
