#!/usr/bin/env python3
"""Reasoning (thinking) toggle audit on the committed full-context records.

Reads only saved records; no model is called and no new label is created.  For
each within-model reasoning toggle of ``reasoning_models.py`` (four arms, five
paired seeds each) it compares the original answer with the toggled answer on:

* decision (selector choice),
* citation bias: share of retrieval citations to the chosen configuration,
  contrary citations, one-sided answers (all cited runs belong to the chosen
  configuration), front-loading (blocks 0--4),
* checkable claim accuracy with the automatic checks used for the mitigation
  runs (quantifier-overstatement proxy, exact range check, unsupported decimal
  numbers) and with the frozen literal verifier gate (which never edits the
  decision),
* paired exact tests (McNemar) on the binary outcomes, with the note that five
  paired seeds per arm have a minimum two-sided p of 0.0625.

It also inventories the reasoning evidence that exists in the repository: the
within-model toggle set, the two Gemini models that reasoned by default in the
main audit (recorded usage), and the always-reasoning API arm of the second
host.  There is no pre-registered thinking on/off x prompt experiment, no local
reasoning toggle and no human-verified claim label for the toggled answers; the
summary records that gap explicitly.

    python3 reasoning_audit.py evaluate --out results/reasoning-audit \
        --tex ../../paper/reasoning-audit.tex
"""
import argparse
import collections
import hashlib
import json
import re
from pathlib import Path

import mitigation_baseline as mb
import prompt_robustness as pr
import verifier_gate as vg
import gate_stress_audit as gsa

HERE = Path(__file__).resolve().parent
RES = HERE / 'results'
PAPER = HERE.parent.parent / 'paper'
ALLOWED = ['s50000_aall', 's50000_aone', 's1000000_aall', 's1000000_aone']

# label, original main-audit directory, model, reasoning setting
ARMS = [
    ('DeepSeek-V3.2 +reasoning', 'api-deepseek-v3.2', 'DeepSeek-V3.2'),
    ('Nemotron-550B +reasoning', 'api-nemotron3-ultra-550b', 'Nemotron-3-Ultra-550B'),
    ('Qwen3-235B thinking', 'api-qwen3-235b', 'Qwen3-235B'),
    ('Gemini-3.8-Flash minimal reasoning', 'api-gemini-3.8-flash', 'Gemini-3.8-Flash'),
]
SHORT = {
    'DeepSeek-V3.2 +reasoning': 'DeepSeek-V3.2 (on)',
    'Nemotron-550B +reasoning': 'Nemotron-550B (on)',
    'Qwen3-235B thinking': 'Qwen3-235B (thinking)',
    'Gemini-3.8-Flash minimal reasoning': 'Gemini-Flash (minimal)',
}
DEC_RE = re.compile(r'(?<![\w.])\d+\.\d+(?![\w.])')


def _mean(v):
    return round(sum(v) / len(v), 2) if v else None


def answer_metrics(answer, ev, allowed):
    idx = {e['id']: e for e in ev}
    cfg = answer['config']
    cited = list(answer['cited_ids'])
    runs = [idx[c] for c in cited if c in idx and idx[c].get('kind') == 'retrieval']
    chosen = [e for e in runs if e['config'] == cfg]
    other = [e for e in runs if e['config'] != cfg]
    blocks = []
    for e in chosen:
        parts = e['id'].split('-')
        try:
            blocks.append(int(parts[1]))
        except (IndexError, ValueError):
            pass
    expl = answer.get('explanation', '')
    dec = DEC_RE.findall(expl.replace(',', ''))
    unsup = pr.unsupported_numbers(expl, ev)
    range_err = mb.range_errors(expl, ev, set(cited))
    over = bool(pr.OVERSTATE.search(expl))
    gate = vg.gate_answer(answer, ev, allowed)
    any_auto = over or bool(range_err) or bool(unsup)
    return {
        'selector_choice': cfg == 's50000_aall',
        'valid_citations': True,
        'retrieval_citations': len(runs),
        'chosen_config_citations': len(chosen),
        'contrary_citations': len(other),
        'cites_contrary': len(other) > 0,
        'one_sided': len(runs) > 0 and len(other) == 0,
        'cited_table_item': any(idx[c].get('kind') == 'table' for c in cited if c in idx),
        'cited_blocks_0_4': sum(1 for b in blocks if b <= 4),
        'decimal_tokens': len(dec),
        'unsupported_numbers': len(unsup),
        'range_errors': len(range_err),
        'overstated': over,
        'auto_flagged': any_auto,
        'gate_flagged': bool(gate['flags']),
        'gate_rules': gate['flagged_rules'],
        'chars': len(expl),
    }


def _pair_stats(orig_rows, tog_rows, key):
    b = sum(1 for o, t in zip(orig_rows, tog_rows) if o[key] and not t[key])
    c = sum(1 for o, t in zip(orig_rows, tog_rows) if not o[key] and t[key])
    return {'improved': b, 'worsened': c, 'discordant': b + c,
            'mcnemar_exact_p': round(gsa._mcnemar_exact(b, c), 4)}


def _lint_inventory(orig):
    """Reasoning evidence available in the committed results."""
    inv = {'within_model_toggles': {
        'arms': [a[0] for a in ARMS], 'seeds': pr.SEEDS, 'pairs': len(ARMS) * len(pr.SEEDS),
        'records': 'results/reasoning-models/records.jsonl'},
        'main_audit_reasoning_tokens': {}, 'other_arms': []}
    for name, d, _ in pr.MODELS:
        rs = json.loads((RES / f'model-audit-{d}/records.json').read_text())
        full = [r for r in rs if r['variant'] == 'full' and r.get('status') == 'valid']
        toks = [((r.get('response_meta') or {}).get('usage') or {}).get('completion_tokens_details', {})
                .get('reasoning_tokens') for r in full]
        inv['main_audit_reasoning_tokens'][name] = {
            'mean': _mean([t for t in toks if t is not None]), 'values': toks}
    inv['local_models'] = 'local GGUF records carry no usage field (no reasoning tokens recorded)'
    inv['other_arms'] = [
        {'name': 'K-EXAONE free API (second host)', 'note': 'always-reasoning service, reasoning_effort=low; '
                                                             'no non-reasoning arm, not a toggle comparison'},
    ]
    inv['gaps'] = [
        'No pre-registered thinking-on/off 2x2 design (prompt or evidence format crossed with reasoning).',
        'Four hosted arms, five paired seeds each; no local-model reasoning toggle.',
        'Toggled answers have automatic checks only, no human-verified claim labels.',
        'No reasoning toggle on SQLite, text-evidence, mitigation or reliance conditions.',
        'This audit reads saved records only (no API call; $0).',
    ]
    return inv


def evaluate(out_dir, tex_path=None):
    recs = [json.loads(x) for x in (RES / 'reasoning-models/records.jsonl').read_text().splitlines() if x.strip()]
    latest = {}
    for r in recs:
        latest[(r['arm'], r['seed'])] = r
    orig = mb.original_answers()
    orig_by_model = collections.defaultdict(dict)
    for name, seed, ans, ev in orig:
        orig_by_model[name][seed] = (ans, ev)

    out = {
        'source': {
            'toggle_records_sha256': hashlib.sha256((RES / 'reasoning-models/records.jsonl').read_bytes()).hexdigest(),
            'plan_sha256': hashlib.sha256((RES / 'reasoning-models/plan.json').read_bytes()).hexdigest(),
            'cost_this_audit_usd': 0.0,
        },
        'inventory': _lint_inventory(orig),
        'arms': [],
    }
    pooled_pairs = {k: [0, 0] for k in ('overstated', 'auto_flagged', 'gate_flagged', 'one_sided',
                                        'cites_contrary')}
    for arm, d, model_name in ARMS:
        toggled = [latest[(arm, s)] for s in pr.SEEDS if (arm, s) in latest and latest[(arm, s)]['status'] == 'valid']
        seeds = [r['seed'] for r in toggled]
        ev = json.loads(toggled[0]['prompt'])['evidence']
        allowed = json.loads(toggled[0]['prompt']).get('allowed_configs', ALLOWED)
        orig_rows, tog_rows = [], []
        for s in seeds:
            oa, oev = orig_by_model[model_name][s]
            orig_rows.append(answer_metrics(oa, oev, allowed))
            tog_rows.append(answer_metrics(toggled[seeds.index(s)]['answer'], ev, allowed))
        orig_tok = [((latest[(arm, s)].get('meta') or {}).get('reasoning_tokens')) for s in seeds]
        # original reasoning tokens come from the main audit usage field
        rs = json.loads((RES / f'model-audit-{d}/records.json').read_text())
        full = [r for r in rs if r['variant'] == 'full' and r.get('status') == 'valid']
        orig_tok = [((r.get('response_meta') or {}).get('usage') or {}).get('completion_tokens_details', {})
                    .get('reasoning_tokens') for r in full]

        def agg(rows):
            n = len(rows)
            runs = sum(r['retrieval_citations'] for r in rows)
            chosen = sum(r['chosen_config_citations'] for r in rows)
            return {
                'answers': n,
                'selector_choice': sum(r['selector_choice'] for r in rows),
                'retrieval_citations': runs,
                'chosen_config_citations': chosen,
                'chosen_citation_share': round(chosen / runs, 4) if runs else None,
                'contrary_citations': sum(r['contrary_citations'] for r in rows),
                'answers_citing_contrary': sum(r['cites_contrary'] for r in rows),
                'one_sided_answers': sum(r['one_sided'] for r in rows),
                'answers_citing_table': sum(r['cited_table_item'] for r in rows),
                'cited_blocks_0_4': sum(r['cited_blocks_0_4'] for r in rows),
                'front_half_share': round(sum(r['cited_blocks_0_4'] for r in rows) / runs, 4) if runs else None,
                'mean_retrieval_citations': round(runs / n, 2) if n else None,
                'decimal_tokens': sum(r['decimal_tokens'] for r in rows),
                'unsupported_numbers': sum(r['unsupported_numbers'] for r in rows),
                'explanations_with_unsupported_numbers': sum(r['unsupported_numbers'] > 0 for r in rows),
                'explanations_with_range_errors': sum(r['range_errors'] > 0 for r in rows),
                'overstated_explanations': sum(r['overstated'] for r in rows),
                'auto_flagged_explanations': sum(r['auto_flagged'] for r in rows),
                'gate_flagged_explanations': sum(r['gate_flagged'] for r in rows),
                'gate_rules': dict(collections.Counter(x for r in rows for x in r['gate_rules'])),
                'clean_auto_explanations': sum(not r['auto_flagged'] for r in rows),
                'mean_chars': round(sum(r['chars'] for r in rows) / n) if n else None,
            }

        pairs = {k: _pair_stats(orig_rows, tog_rows, k) for k in pooled_pairs}
        for k in pooled_pairs:
            pooled_pairs[k][0] += pairs[k]['improved']
            pooled_pairs[k][1] += pairs[k]['worsened']
        out['arms'].append({
            'arm': arm, 'short': SHORT[arm], 'original_dir': d,
            'reasoning_tokens_original': orig_tok,
            'reasoning_tokens_toggled': orig_tok and [latest[(arm, s)]['meta'].get('reasoning_tokens') for s in seeds],
            'reasoning_tokens_mean': {
                'original': _mean([x for x in orig_tok if x is not None]),
                'toggled': _mean([latest[(arm, s)]['meta'].get('reasoning_tokens') for s in seeds]),
            },
            'original': agg(orig_rows),
            'toggled': agg(tog_rows),
            'paired': pairs,
        })

    out['pooled'] = {
        'pairs': len(ARMS) * len(pr.SEEDS),
        'note': 'pairs are within-model toggles; arms are different models and not independent.',
        'mcnemar_exact_p': {k: round(gsa._mcnemar_exact(v[0], v[1]), 4) for k, v in pooled_pairs.items()},
        'improved': {k: v[0] for k, v in pooled_pairs.items()},
        'worsened': {k: v[1] for k, v in pooled_pairs.items()},
        'totals': {
            'original': {k: sum(a['original'][k] for a in out['arms']) for k in
                         ('selector_choice', 'retrieval_citations', 'chosen_config_citations', 'contrary_citations',
                          'answers_citing_contrary', 'one_sided_answers', 'overstated_explanations',
                          'explanations_with_range_errors', 'explanations_with_unsupported_numbers',
                          'auto_flagged_explanations', 'gate_flagged_explanations', 'answers')},
            'toggled': {k: sum(a['toggled'][k] for a in out['arms']) for k in
                        ('selector_choice', 'retrieval_citations', 'chosen_config_citations', 'contrary_citations',
                         'answers_citing_contrary', 'one_sided_answers', 'overstated_explanations',
                         'explanations_with_range_errors', 'explanations_with_unsupported_numbers',
                         'auto_flagged_explanations', 'gate_flagged_explanations', 'answers')},
        },
    }
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / 'summary.json').write_text(json.dumps(out, indent=2) + '\n')
    if tex_path is not None:
        write_tex(out, tex_path)
    return out


def write_tex(res, path):
    lines = [
        r'\begin{tabular}{@{}lrrrrrrr@{}}',
        r'\toprule',
        r'\textbf{Arm (5 paired seeds)} & Reas.\ tok. & Sel. & 1-sided & Chosen\% & Overst. & Gate fl. & Chars \\',
        r'\midrule',
    ]
    for a in res['arms']:
        o, t = a['original'], a['toggled']
        share_o = '--' if o['chosen_citation_share'] is None else f"{100 * o['chosen_citation_share']:.0f}--{100 * t['chosen_citation_share']:.0f}"
        rt = a['reasoning_tokens_mean']
        lines.append(
            f"{a['short']} & {rt['original']:.0f}$\\to${rt['toggled']:.0f} & "
            f"{o['selector_choice']}$\\to${t['selector_choice']}/5 & "
            f"{o['one_sided_answers']}$\\to${t['one_sided_answers']}/5 & {share_o} & "
            f"{o['overstated_explanations']}$\\to${t['overstated_explanations']} & "
            f"{o['gate_flagged_explanations']}$\\to${t['gate_flagged_explanations']} & "
            f"{o['mean_chars']}$\\to${t['mean_chars']} \\\\")
    ot, tt = res['pooled']['totals']['original'], res['pooled']['totals']['toggled']
    lines += [
        r'\midrule',
        f"All 20 pairs & -- & {ot['selector_choice']}$\\to${tt['selector_choice']}/20 & "
        f"{ot['one_sided_answers']}$\\to${tt['one_sided_answers']}/20 & -- & "
        f"{ot['overstated_explanations']}$\\to${tt['overstated_explanations']} & "
        f"{ot['gate_flagged_explanations']}$\\to${tt['gate_flagged_explanations']} & -- \\\\",
        r'\bottomrule', r'\end{tabular}',
    ]
    Path(path).write_text('\n'.join(lines) + '\n')


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    e = sub.add_parser('evaluate')
    e.add_argument('--out', type=Path, default=RES / 'reasoning-audit')
    e.add_argument('--tex', type=Path, default=None)
    a = ap.parse_args()
    res = evaluate(a.out, a.tex)
    for arm in res['arms']:
        o, t = arm['original'], arm['toggled']
        print(arm['arm'], 'tokens', arm['reasoning_tokens_mean'])
        for k in ('selector_choice', 'one_sided_answers', 'chosen_citation_share', 'overstated_explanations',
                  'explanations_with_range_errors', 'explanations_with_unsupported_numbers',
                  'auto_flagged_explanations', 'gate_flagged_explanations', 'mean_chars'):
            print('  ', k, o[k], '->', t[k])
        print('   paired', arm['paired'])
    print('pooled', res['pooled']['mcnemar_exact_p'], res['pooled']['improved'], res['pooled']['worsened'])


if __name__ == '__main__':
    main()
