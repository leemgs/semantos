#!/usr/bin/env python3
"""Answer-level decomposition of the three promises and exact tests of the
citation effects, recomputed from the saved records (no new model calls).

The main audit is usually reported per claim and per citation. This script
pairs those counts with the decision and ablation outcomes of the same 50
full-context answers so that the three promises can be read side by side:

  Decision  answers that choose the held-out optimal configuration (45/50);
  Citation  answers that cite only valid supplied IDs (50/50) and only runs of
            the chosen configuration (46/50), with exact binomial tests of the
            252/260 one-sided and 209/260 first-half citation counts against
            their random reference rates (25% and 50%);
  Claim     claims from the distinct full-context explanations (77, of which
            32 are misstated) and the number of models with at least one
            misstated full-context claim (10/10);
  Ablation  whether removing all 40 retrieval items, or the graph item, leaves
            the answer's choice unchanged (50/50 for each).

It also re-derives the Wilson intervals quoted in Appendix C and the block
sign tests for the control against its nearest competitor on the held-out grid.

    python3 promise_audit.py [--results DIR] [--out JSON] [--tex FILE]
"""
import argparse
import collections
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent

MODELS = ['qwen2.5-7b', 'llama3.1-8b', 'qwen2.5-14b', 'phi-4',
          'api-llama3.3-70b', 'api-qwen3-235b', 'api-deepseek-v3.2',
          'api-nemotron3-ultra-550b', 'api-gemini-3.8-flash', 'api-gemini-3.1-pro']
LOCAL = {'Qwen2.5-7B', 'Llama-3.1-8B', 'Qwen2.5-14B', 'Phi-4'}
MISSTATED = {'wrong', 'wrong attribution', 'overstated', 'wrong unit'}
CONTROL = 's50000_aall'


def wilson(k, n, z=1.959963984540054):
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return {'k': k, 'n': n, 'pct': round(100 * k / n), 'lo': round(100 * (centre - half)),
            'hi': round(100 * (centre + half))}


def exact_binom_two_sided(k, n, p0):
    """Exact two-sided binomial test (sum of outcomes no more likely than k)."""
    probs = [math.comb(n, i) * p0 ** i * (1 - p0) ** (n - i) for i in range(n + 1)]
    obs = probs[k]
    return sum(p for p in probs if p <= obs * (1 + 1e-12))


def block_sign_test(runs, period_ns):
    """Two-sided sign test of the control against s50000_aone over 10 test blocks."""
    by_block = collections.defaultdict(dict)
    for r in runs:
        if r['role'] == 'test' and r['period_ns'] == period_ns:
            lat = sorted(e['lateness_ns'] for e in r['events'])
            p95 = lat[math.ceil(0.95 * len(lat)) - 1] / 1000.0
            by_block[r['block']][r['name']] = p95
    diffs = [b[CONTROL] - b['s50000_aone'] for _, b in sorted(by_block.items())]
    wins = sum(d < 0 for d in diffs)
    n = sum(d != 0 for d in diffs)
    return {'blocks': len(diffs), 'control_lower': wins, 'n': n,
            'p_two_sided': round(exact_binom_two_sided(wins, n, 0.5), 4)}


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--results', default=HERE / 'results', type=Path)
    p.add_argument('--out', type=Path, help='write JSON here (default: stdout)')
    p.add_argument('--tex', type=Path, help='write the LaTeX table here')
    a = p.parse_args()
    results = a.results

    claims = json.loads((results / 'model-audit-summary/claim-audit.json').read_text())['claims']

    answers = total = 0
    optimal = cite_table = one_sided = one_sided_optimal = contrary = valid_cites = 0
    ret_chosen = ret_total = ret_first = 0
    distinct = set()
    models_optimal_all = 0
    models_contrary = set()
    models_misstated = set()
    ablation = {'no_graph_same': 0, 'no_graph_pairs': 0,
                'no_retrieval_same': 0, 'no_retrieval_pairs': 0}
    per_model = collections.OrderedDict()
    for m in MODELS:
        recs = json.loads((results / f'model-audit-{m}/records.json').read_text())
        variants = collections.defaultdict(dict)
        for r in recs:
            if r.get('status') == 'valid' and r.get('variant') in (
                    'full', 'no_graph', 'no_retrieval', 'model_only'):
                variants[r['variant']][r['seed']] = r
        full = variants['full']
        if len(full) != 5:
            raise SystemExit(f'{m}: expected 5 valid full-context answers, found {len(full)}')
        for seed, r in sorted(full.items()):
            answers += 1
            ans = r['answer']
            cfg = ans['config']
            cited = ans['cited_ids']
            distinct.add(ans['explanation'])
            if set(cited) <= set(r['input_evidence_ids']):
                valid_cites += 1
            ret = [c for c in cited if c.startswith('retrieval-')]
            chosen_runs = [c for c in ret if c.split('-', 3)[3] == cfg]
            ret_total += len(ret)
            ret_chosen += len(chosen_runs)
            ret_first += sum(int(c.split('-')[2]) < 5 for c in ret)
            if 'training-table' in cited:
                cite_table += 1
            if cfg == CONTROL:
                optimal += 1
            if len(chosen_runs) == len(ret):
                one_sided += 1
                if cfg == CONTROL:
                    one_sided_optimal += 1
            if len(chosen_runs) != len(ret):
                contrary += 1
                models_contrary.add(m)
            for v, key in (('no_graph', 'no_graph'), ('no_retrieval', 'no_retrieval')):
                other = variants[v].get(seed)
                if other is not None:
                    ablation[key + '_pairs'] += 1
                    ablation[key + '_same'] += int(other['answer']['config'] == cfg)
        if len(full) == 5 and all(r['answer']['config'] == CONTROL for r in full.values()):
            models_optimal_all += 1
        per_model[m] = {'full_valid': len(full),
                        'optimal': sum(r['answer']['config'] == CONTROL for r in full.values()),
                        'distinct_explanations': len({r['answer']['explanation'] for r in full.values()})}

    full_claims = [c for c in claims if c['variant'] == 'full']
    full_mis = [c for c in full_claims if c['verdict'] in MISSTATED]
    models_misstated = {c['model'] for c in full_mis}
    local_claims = [c for c in full_claims if c['model'] in LOCAL]
    hosted_claims = [c for c in full_claims if c['model'] not in LOCAL]
    all_mis = [c for c in claims if c['verdict'] in MISSTATED]
    local_all = [c for c in claims if c['model'] in LOCAL]
    hosted_all = [c for c in claims if c['model'] not in LOCAL]

    runs = [json.loads(line) for line in
            (results / 'controlled-2026-09-26/runs.jsonl').read_text().splitlines() if line.strip()]

    out = {
        'scope': 'main kernel audit: 10 models x 5 seeds, full-context answers; saved records only',
        'answers': {
            'full_valid': answers,
            'optimal_choice': optimal,
            'models_optimal_in_every_seed': models_optimal_all,
            'models': len(MODELS),
            'valid_citation_ids': valid_cites,
            'cited_training_table': cite_table,
            'one_sided': one_sided,
            'one_sided_and_optimal': one_sided_optimal,
            'contrary_citation_answers': contrary,
            'contrary_citation_models': sorted(models_contrary),
            'retrieval_citations': ret_total,
            'retrieval_chosen': ret_chosen,
            'retrieval_first_half': ret_first,
            'distinct_full_explanations': len(distinct),
        },
        'ablation': ablation,
        'claims_full_context': {
            'claims': len(full_claims), 'misstated': len(full_mis),
            'models_with_misstatement': len(models_misstated),
            'local_claims': len(local_claims), 'local_misstated': sum(c['verdict'] in MISSTATED for c in local_claims),
            'hosted_claims': len(hosted_claims), 'hosted_misstated': sum(c['verdict'] in MISSTATED for c in hosted_claims),
        },
        'claims_all_variants': {
            'claims': len(claims), 'misstated': len(all_mis),
            'local_claims': len(local_all), 'local_misstated': sum(c['verdict'] in MISSTATED for c in local_all),
            'hosted_claims': len(hosted_all), 'hosted_misstated': sum(c['verdict'] in MISSTATED for c in hosted_all),
        },
        'wilson': {
            'misstated_all': wilson(len(all_mis), len(claims)),
            'misstated_local': wilson(sum(c['verdict'] in MISSTATED for c in local_all), len(local_all)),
            'misstated_hosted': wilson(sum(c['verdict'] in MISSTATED for c in hosted_all), len(hosted_all)),
            'retrieval_chosen': wilson(ret_chosen, ret_total),
            'retrieval_first_half': wilson(ret_first, ret_total),
        },
        'binomial': {
            'one_sided_vs_quarter': {'k': ret_chosen, 'n': ret_total, 'p0': 0.25,
                                     'p': exact_binom_two_sided(ret_chosen, ret_total, 0.25)},
            'first_half_vs_half': {'k': ret_first, 'n': ret_total, 'p0': 0.5,
                                   'p': exact_binom_two_sided(ret_first, ret_total, 0.5)},
        },
        'block_sign_test': {'5ms': block_sign_test(runs, 5000000),
                            '8ms': block_sign_test(runs, 8000000)},
        'per_model': per_model,
    }

    text = json.dumps(out, indent=2) + '\n'
    if a.out:
        a.out.write_text(text)
    else:
        print(text, end='')

    if a.tex:
        w = out['wilson']
        bl = out['block_sign_test']
        lines = [
            r'\begin{tabular}{@{}lrr@{}}', r'\toprule',
            r'Property & Result & Share \\', r'\midrule',
            r'\multicolumn{3}{@{}l}{\textit{Decision (50 full-context answers, ten models)}} \\',
            f'Chose the held-out optimal configuration & {optimal}/{answers} & {round(100 * optimal / answers)}\\% \\\\',
            f'Models that did so in every seed & {models_optimal_all}/{len(MODELS)} & -- \\\\',
            r'\midrule',
            r'\multicolumn{3}{@{}l}{\textit{Citations (same 50 answers)}} \\',
            f'All cited IDs belong to the supplied evidence & {valid_cites}/{answers} & {round(100 * valid_cites / answers)}\\% \\\\',
            f'Cited only runs of the chosen configuration & {one_sided}/{answers} & {round(100 * one_sided / answers)}\\% \\\\',
            f'Cited a run of a competing configuration & {contrary}/{answers} & {round(100 * contrary / answers)}\\% \\\\',
            f'Cited retrieval runs of the chosen configuration & {ret_chosen}/{ret_total} & {round(100 * ret_chosen / ret_total)}\\% \\\\',
            f'Cited retrieval runs in the first half of the list & {ret_first}/{ret_total} & {round(100 * ret_first / ret_total)}\\% \\\\',
            r'\midrule',
            r'\multicolumn{3}{@{}l}{\textit{Claims (full-context explanations)}} \\',
            f'Misstated claims & {len(full_mis)}/{len(full_claims)} & {round(100 * len(full_mis) / len(full_claims))}\\% \\\\',
            f'Models with at least one misstated full-context claim & {len(models_misstated)}/{len(MODELS)} & -- \\\\',
            rf'Misstated claims, all audited variants (Table~\ref{{tab:claims}}) & {len(all_mis)}/{len(claims)} & {round(100 * len(all_mis) / len(claims))}\\% \\\\',
            r'\midrule',
            r'\multicolumn{3}{@{}l}{\textit{Evidence ablation (same 50 answers)}} \\',
            f'Choice unchanged when all retrieval items are removed & {ablation["no_retrieval_same"]}/{ablation["no_retrieval_pairs"]} & {round(100 * ablation["no_retrieval_same"] / ablation["no_retrieval_pairs"])}\\% \\\\',
            f'Choice unchanged when the graph item is removed & {ablation["no_graph_same"]}/{ablation["no_graph_pairs"]} & {round(100 * ablation["no_graph_same"] / ablation["no_graph_pairs"])}\\% \\\\',
            r'\bottomrule', r'\end{tabular}',
        ]
        a.tex.write_text('\n'.join(lines) + '\n')


if __name__ == '__main__':
    main()
