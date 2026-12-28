#!/usr/bin/env python3
"""Claim-boundary taxonomy and expanded-set programmatic audit (saved data only).

Round 3 Task A (paper/annotation-round3/taskA-adjudication.csv) reconciled the
119 blind-extracted spans of the 27 distinct full-context explanations against
the 97 audited claims: 82 spans express an audited claim, 11 are fragments of
another span, 5 are period setup values and 21 are further quantitative or
comparative statements the audit did not list.

This script does three things deterministically from the committed records:

1. Formalises the claim-boundary taxonomy used by the reconciliation:
   audited-claim spans (match), duplicate fragments, unlisted quantitative or
   comparative statements (extra) and non-claim setup values.  It checks that
   every row of taskA-adjudication.csv matches the annotator sheet, and
   reports coverage of the annotator's spans before and after adding the 21
   extra statements.

2. Catalogs the 21 unlisted statements and checks each one programmatically
   against the frozen measurements, recomputed from the raw run log
   (results/controlled-2026-09-26/runs.jsonl: training means over the ten 2 ms
   training runs per configuration, and the forty 3 ms retrieval runs), after
   asserting that the recomputation equals the evidence list shown to the
   models.  The verdicts are *programmatic* deterministic checks (supported /
   overstated / wrong), NOT human blind labels.  The 97 audited claims keep
   their author-verified and blind-annotator labels; the expanded counts are a
   sensitivity analysis pairing those labels with these rule checks and are
   reported as such.

3. Writes a JSON summary and the LaTeX catalog table (claim-boundary.tex);
   reproduce_paper.py recomputes both and checks the quoted numbers.

    python3 claim_boundary.py [--results DIR] [--round3 DIR] [--out JSON] [--tex FILE]
"""
import argparse
import collections
import csv
import json
import math
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import claim_review_agreement as cra  # noqa: E402
import controlled_kernel as ck  # noqa: E402

SHORT = {'Qwen2.5-7B': 'Qwen-7B', 'Llama-3.1-8B': 'Llama-8B', 'Qwen2.5-14B': 'Qwen-14B',
         'Phi-4': 'Phi-4', 'Llama-3.3-70B': 'Llama-70B', 'Qwen3-235B': 'Qwen3-235B',
         'DeepSeek-V3.2': 'DeepSeek-V3.2', 'Nemotron-3-Ultra-550B': 'Nemotron-550B',
         'Gemini-3.8-Flash': 'Gemini-Flash', 'Gemini-3.1-Pro': 'Gemini-Pro'}
LOCAL = {'Qwen2.5-7B', 'Llama-3.1-8B', 'Qwen2.5-14B', 'Phi-4'}
MISSTATED = {'wrong', 'wrong attribution', 'overstated', 'wrong unit'}
CFGS = ['s50000_aall', 's50000_aone', 's1000000_aall', 's1000000_aone']
CONTROL = 's50000_aall'
NON_DEFAULT = 's50000_aone'


def wil(k, n):
    return [round(v, 4) for v in cra.wilson(k, n)]


def load_runs(path):
    return [json.loads(x) for x in Path(path).read_text().splitlines() if x.strip()]


def evidence_from_runs(runs):
    """Recompute the frozen evidence facts from the raw controlled run log (microseconds)."""
    ret = {c: {} for c in CFGS}
    for r in runs:
        if r['role'] == 'retrieval' and r['period_ns'] == 3_000_000:
            ret[r['name']][r['block']] = ck.quantile(r['events'])
    train = {c: [] for c in CFGS}
    for r in runs:
        if r['role'] == 'train' and r['period_ns'] == 2_000_000:
            train[r['name']].append(ck.quantile(r['events']))
    table = {c: round(statistics.mean(train[c]), 4) for c in CFGS}
    blocks = sorted(ret[CONTROL])
    wins = collections.Counter()
    for b in blocks:
        wins[min(CFGS, key=lambda c: ret[c][b])] += 1
    vals = {c: [ret[c][b] for b in blocks] for c in CFGS}
    stats = {}
    for c in CFGS:
        v = vals[c]
        stats[c] = {'min': round(min(v), 3), 'max': round(max(v), 3), 'mean': round(statistics.mean(v), 3),
                    'sd': round(statistics.pstdev(v), 3)}
    return {'ret': ret, 'vals': vals, 'blocks': blocks, 'table': table, 'wins': dict(wins), 'stats': stats}


def prompt_evidence(results):
    """The evidence list of one valid full-context answer (what the models actually saw)."""
    rec = json.loads((results / 'model-audit-api-deepseek-v3.2/records.json').read_text())
    r = next(x for x in rec if x['variant'] == 'full' and x['status'] == 'valid')
    return json.loads(r['prompt'])['evidence']


def check_recomputed(ev, pe):
    ret = {(e['config'], int(e['id'].split('-')[2])): e['p95_us'] for e in pe if e['kind'] == 'retrieval'}
    for c in CFGS:
        for b in ev['blocks']:
            if abs(ev['ret'][c][b] - ret[(c, b)]) > 1e-6:
                return False
    table = next(e for e in pe if e['kind'] == 'table')['values']
    return all(abs(ev['table'][c] - table[c]) < 1e-9 for c in CFGS)


def specs(ev):
    """One deterministic programmatic check per adjudicated extra span.

    Each entry returns (verdict, detail): 'supported' when the statement holds
    on the frozen measurements, 'overstated' for a universal/significance claim
    that the evidence overstates (the paper's predeclared rule), and 'wrong'
    if a value, range, ranking or variability claim fails the check.
    """
    st, table, wins = ev['stats'], ev['table'], ev['wins']
    vals = ev['vals']
    lo = {c: st[c]['min'] for c in CFGS}
    hi = {c: st[c]['max'] for c in CFGS}
    mean = {c: st[c]['mean'] for c in CFGS}
    sd = {c: st[c]['sd'] for c in CFGS}
    n_blocks = len(ev['blocks'])
    aall_lowest = wins.get(CONTROL, 0)
    # per-block aall strictly lower than the best of the three competitors
    lower_all = sum(1 for b in ev['blocks']
                    if all(ev['ret'][CONTROL][b] < ev['ret'][c][b] for c in CFGS if c != CONTROL))
    under150 = sum(1 for v in vals[CONTROL] if v < 150)
    aone_under100 = sum(1 for v in vals[NON_DEFAULT] if v < 100)
    paired_higher = sum(1 for b in ev['blocks'] if ev['ret'][NON_DEFAULT][b] > ev['ret'][CONTROL][b])
    gmin_val, gmin_cfg, gmin_b = min(((ev['ret'][c][b], c, b) for c in CFGS for b in ev['blocks']))
    gmin_id = f'retrieval-3-{gmin_b}-{gmin_cfg}'
    min_1ms = min(lo['s1000000_aall'], lo['s1000000_aone'])
    max_1ms = max(hi['s1000000_aall'], hi['s1000000_aone'])
    lowest_worst = min(CFGS, key=lambda c: hi[c])
    fmt = lambda x: f'{x:.2f}'.rstrip('0').rstrip('.')

    def sup(ok, good, bad, wrong_verdict='wrong'):
        return ('supported', good) if ok else (wrong_verdict, bad)

    def regularity(ok_all):
        # a universal quantifier is overstated when the configuration is not lowest in every block
        return ('supported', f'lowest in {aall_lowest}/{n_blocks} blocks') if ok_all else \
               ('overstated', f'lowest in {aall_lowest}/{n_blocks} blocks, not all')

    S = {
        ('E01', 0): ('ranking', lambda: sup(
            min(table, key=table.get) == CONTROL and min(mean, key=mean.get) == CONTROL,
            f'lowest on training table ({fmt(table[CONTROL])}) and retrieval mean ({fmt(mean[CONTROL])})',
            'not lowest on the supplied summaries')),
        ('E03', 2): ('significance', lambda: ('overstated', 'no significance test is supplied (predeclared rule)')),
        ('E03', 3): ('regularity', lambda: regularity(lower_all == n_blocks)),
        ('E04', 0): ('regularity', lambda: regularity(aall_lowest == n_blocks)),
        ('E05', 2): ('variability', lambda: sup(
            sd[CONTROL] == min(sd.values()) and mean[CONTROL] == min(mean.values()),
            f'lowest SD ({fmt(sd[CONTROL])} us) and mean ({fmt(mean[CONTROL])} us) of four',
            'not the smallest SD and mean')),
        ('E07', 2): ('variability', lambda: sup(
            sd[CONTROL] == min(sd.values()) and mean[CONTROL] == min(mean.values()),
            f'lowest SD ({fmt(sd[CONTROL])}) and mean ({fmt(mean[CONTROL])})',
            'not the most consistent and lowest')),
        ('E09', 0): ('regularity', lambda: regularity(aall_lowest == n_blocks)),
        ('E10', 0): ('regularity', lambda: regularity(aall_lowest == n_blocks)),
        ('E11', 3): ('quantity', lambda: sup(
            under150 > n_blocks / 2, f'{under150}/{n_blocks} runs below 150 us (maximum {fmt(hi[CONTROL])})',
            f'only {under150}/{n_blocks} below 150 us')),
        ('E12', 4): ('regularity', lambda: sup(
            all(v < mean[NON_DEFAULT] for v in vals[CONTROL]) and aall_lowest > n_blocks / 2,
            f'10/10 <= {fmt(hi[CONTROL])} us, below next config mean {fmt(mean[NON_DEFAULT])}; lowest in {aall_lowest}/{n_blocks}',
            'not consistently low')),
        ('E13', 5): ('quantity', lambda: sup(
            under150 > n_blocks / 2, f'{under150}/{n_blocks} runs below 150 us (maximum {fmt(hi[CONTROL])})',
            f'only {under150}/{n_blocks} below 150 us')),
        ('E12', 7): ('quantity', lambda: sup(
            abs(hi[NON_DEFAULT] - 571.84) < 0.01, f's50000_aone maximum {fmt(hi[NON_DEFAULT])} us',
            f's50000_aone maximum is {fmt(hi[NON_DEFAULT])} us')),
        ('E12', 8): ('quantity', lambda: sup(
            min_1ms > 748, f'lowest of both s1000000 runs {fmt(min_1ms)} us ({fmt(min_1ms)} > 748)',
            f'lowest s1000000 run is {fmt(min_1ms)} us')),
        ('E12', 9): ('ranking', lambda: sup(
            lowest_worst == CONTROL, f'lowest maximum (worst-case) {fmt(hi[CONTROL])} us vs next {fmt(sorted(hi.values())[1])}',
            f'worst-case lowest is {lowest_worst}')),
        ('E14', 4): ('regularity', lambda: sup(
            hi[CONTROL] < lo['s1000000_aall'],
            f's50000_aall maximum {fmt(hi[CONTROL])} < s1000000_aall minimum {fmt(lo["s1000000_aall"])}',
            'ranges overlap')),
        ('E14', 6): ('quantity', lambda: sup(
            85.033 in [round(v, 3) for v in vals[NON_DEFAULT]] and aone_under100 >= 1,
            f'85.033 is a run; {aone_under100}/{n_blocks} s50000_aone runs below 100 us',
            'value not found')),
        ('E14', 7): ('variability', lambda: sup(
            sd[NON_DEFAULT] > sd[CONTROL] and paired_higher > n_blocks / 2 and abs(hi[NON_DEFAULT] - 571.84) < 0.01,
            f'SD {fmt(sd[NON_DEFAULT])} vs {fmt(sd[CONTROL])}; higher in {paired_higher}/{n_blocks} paired blocks; max {fmt(hi[NON_DEFAULT])}',
            'variability comparison fails')),
        ('E15', 6): ('quantity', lambda: sup(
            gmin_cfg == CONTROL and abs(gmin_val - 82.488) < 0.01 and gmin_id == 'retrieval-3-7-s50000_aall',
            f'global minimum {fmt(gmin_val)} us at {gmin_id}',
            f'global minimum is {fmt(gmin_val)} at {gmin_id}')),
        ('E16', 2): ('significance', lambda: ('overstated', 'no significance test is supplied (predeclared rule)')),
        ('E17', 3): ('variability', lambda: sup(
            sd[NON_DEFAULT] > sd[CONTROL],
            f'SD {fmt(sd[NON_DEFAULT])} > {fmt(sd[CONTROL])} (s50000_aone vs s50000_aall)',
            'not more variable')),
        ('E23', 3): ('ranking', lambda: sup(
            min(table, key=table.get) == CONTROL and min(mean, key=mean.get) == CONTROL,
            f'lowest on training table ({fmt(table[CONTROL])}) and retrieval mean ({fmt(mean[CONTROL])})',
            'not lowest on the supplied summaries')),
    }
    return S


def normalise(text):
    t = text.lower().replace('\u00b5', 'u').replace('\u03bc', 'u')
    t = t.replace('values under', 'under').replace('"', '').replace("'", '')
    t = ' '.join(t.split()).strip(' .,;')
    return t


def analyse(results, round3):
    results, round3 = Path(results), Path(round3)
    runs = load_runs(results / 'controlled-2026-09-26/runs.jsonl')
    ev = evidence_from_runs(runs)
    pe = prompt_evidence(results)
    assert check_recomputed(ev, pe), 'recomputed facts differ from the frozen prompt evidence'

    adj = list(csv.DictReader((round3 / 'taskA-adjudication.csv').open(encoding='utf-8-sig')))
    claims_sheet = list(csv.DictReader((round3 / 'taskA-claims.csv').open(encoding='utf-8-sig')))
    spans = [(r['expl_id'], r['span']) for r in claims_sheet if r['span'].strip() and not r['span'].startswith('(copy')]
    if len(adj) != len(spans):
        raise SystemExit('adjudication rows do not match the annotator spans')
    by_e = collections.defaultdict(list)
    for eid, s in spans:
        by_e[eid].append(s)
    for r in adj:
        i = int(r['span_index'])
        if by_e[r['expl_id']][i] != r['span']:
            raise SystemExit(f'span mismatch at {r["expl_id"]}:{i}')
    cats = collections.Counter(r['category'] for r in adj)
    if set(cats) - {'match', 'fragment', 'extra', 'nonclaim'}:
        raise SystemExit(f'unknown categories {sorted(cats)}')

    expls = []
    for line in csv.DictReader((round3 / 'taskA-explanations.csv').open(encoding='utf-8-sig')):
        expls.append((line['expl_id'], line['explanation']))
    import blind_round3 as b3
    models = {}
    for (eid, text), e in zip(expls, b3.explanations()):
        if e['id'] != eid or e['text'] != text:
            raise SystemExit(f'explanation order mismatch at {eid}')
        models[eid] = {'model': e['model'], 'seed': e['seed']}

    audit = json.loads((results / 'model-audit-summary/claim-audit.json').read_text())
    claims = audit['claims']
    verified = [c['verdict'] for c in claims]
    mis_verified = [v in MISSTATED for v in verified]
    annot_files = ['second-annotator-labels.csv', 'third-annotator-labels.csv', 'fourth-annotator-labels.csv']
    annot = [cra.read_annotator(round3.parent / f, len(verified)) for f in annot_files]
    annot_mis = [sum(x in cra.MISSTATED for x in lab) for lab in annot]
    full_claims = [c for c in claims if c['variant'] == 'full']

    extra_rows = [r for r in adj if r['category'] == 'extra']
    S = specs(ev)
    catalog = []
    for r in extra_rows:
        key = (r['expl_id'], int(r['span_index']))
        if key not in S:
            raise SystemExit(f'no programmatic check for extra span {key}')
        mode, fn = S[key]
        verdict, detail = fn()
        m = models[r['expl_id']]
        catalog.append({'expl_id': r['expl_id'], 'span_index': key[1], 'model': m['model'], 'seed': m['seed'],
                        'span': r['span'], 'mode': mode, 'verdict': verdict, 'detail': detail})
    if len(catalog) != 21:
        raise SystemExit(f'expected 21 extra statements, found {len(catalog)}')
    modes = dict(collections.Counter(c['mode'] for c in catalog))
    verdicts = dict(collections.Counter(c['verdict'] for c in catalog))
    local = [c for c in catalog if c['model'] in LOCAL]
    hosted = [c for c in catalog if c['model'] not in LOCAL]
    exact = len({c['span'] for c in catalog})
    norm = len({normalise(c['span']) for c in catalog})

    n_all = len(adj)
    n_substantive = n_all - cats['nonclaim']
    n_expanded = cats['match'] + cats['extra']
    expanded_claims = len(claims) + len(catalog)
    # expanded misstatement counts: verified labels for the 97 claims + programmatic verdicts for the 21 extras
    extra_over = sum(c['verdict'] == 'overstated' for c in catalog)
    extra_wrong = sum(c['verdict'] == 'wrong' for c in catalog)
    extra_bad = extra_over + extra_wrong
    local_claims = [c for c in claims if c['model'] in LOCAL]
    hosted_claims = [c for c in claims if c['model'] not in LOCAL]
    exp_local_bad = sum(c['verdict'] in MISSTATED for c in local_claims) + sum(c['verdict'] != 'supported' for c in local)
    exp_hosted_bad = sum(c['verdict'] in MISSTATED for c in hosted_claims) + sum(c['verdict'] != 'supported' for c in hosted)

    out = {
        'scope': 'saved Linux kernel results and Round 3 reconciliation only; no new model call, no new human label',
        'provenance': 'the 21 extra statements are checked by deterministic programmatic rules on the frozen runs; '
                      'it is NOT blind human annotation; the 97 audited claims keep their author-verified and '
                      'blind-annotator labels',
        'evidence_check': {
            'source': 'results/controlled-2026-09-26/runs.jsonl',
            'retrieval_runs_match_prompt_evidence': True,
            'training_means_match_prompt_evidence': True,
            'training_table_us': ev['table'],
            'retrieval_blocks': len(ev['blocks']),
            'block_wins': ev['wins'],
            'stats_us': ev['stats'],
        },
        'taxonomy': {
            'spans_total': n_all,
            'match': cats['match'], 'fragment': cats['fragment'],
            'extra': cats['extra'], 'nonclaim': cats['nonclaim'],
            'audited_claims_full_context': len(full_claims),
            'audited_claims_covered': len(full_claims),
            'substantive_spans': n_substantive,
            'expanded_substantive_spans': n_expanded,
            'coverage_of_all_spans': round(n_expanded / n_all, 4),
            'coverage_of_all_spans_wilson': wil(n_expanded, n_all),
            'coverage_of_substantive_spans': round(n_expanded / n_substantive, 4),
            'coverage_of_substantive_spans_wilson': wil(n_expanded, n_substantive),
            'explanations_total': len(expls),
            'explanations_with_an_extra': len({r['expl_id'] for r in extra_rows}),
            'explanations_with_only_audited_spans': sum(
                1 for eid, _ in expls
                if {r['category'] for r in adj if r['expl_id'] == eid} == {'match'}),
            'explanations_with_a_non_claim': sum(
                1 for eid, _ in expls
                if any(r['expl_id'] == eid and r['category'] == 'nonclaim' for r in adj)),
            'extra_distinct_exact': exact,
            'extra_distinct_normalised': norm,
        },
        'extra_catalog': catalog,
        'extra_summary': {
            'count': len(catalog), 'modes': modes, 'verdicts': verdicts,
            'supported': verdicts.get('supported', 0), 'overstated': extra_over, 'wrong': extra_wrong,
            'local': {'count': len(local), 'overstated': sum(c['verdict'] == 'overstated' for c in local)},
            'hosted': {'count': len(hosted), 'overstated': sum(c['verdict'] == 'overstated' for c in hosted)},
            'distinct_overstated_exact': len({c['span'] for c in catalog if c['verdict'] == 'overstated'}),
        },
        'expanded_sensitivity': {
            'note': 'pairs the verified (or blind-annotator) labels of the 97 audited claims with the programmatic '
                    'verdicts of the 21 extra statements; a sensitivity bound, not 118 blind human labels',
            'original_verified': {'misstated': sum(mis_verified), 'n': len(claims),
                                  'rate': round(sum(mis_verified) / len(claims), 4),
                                  'wilson': wil(sum(mis_verified), len(claims))},
            'original_annotators': [{'misstated': m, 'n': len(claims), 'rate': round(m / len(claims), 4),
                                     'wilson': wil(m, len(claims))} for m in annot_mis],
            'expanded_verified_plus_programmatic': {
                'misstated': sum(mis_verified) + extra_bad, 'n': expanded_claims,
                'rate': round((sum(mis_verified) + extra_bad) / expanded_claims, 4),
                'wilson': wil(sum(mis_verified) + extra_bad, expanded_claims),
                'local': [exp_local_bad, len(local_claims) + len(local)],
                'hosted': [exp_hosted_bad, len(hosted_claims) + len(hosted)],
                'extra_misstated_programmatic': extra_bad,
            },
            'expanded_annotator_plus_programmatic': [
                {'misstated': m + extra_bad, 'n': expanded_claims,
                 'rate': round((m + extra_bad) / expanded_claims, 4),
                 'wilson': wil(m + extra_bad, expanded_claims)} for m in annot_mis],
        },
    }
    return out


def tex_escape(s):
    s = s.replace('\\', r'\textbackslash{}')
    for a, b in (('&', r'\&'), ('%', r'\%'), ('$', r'\$'), ('#', r'\#'), ('_', r'\_'),
                 ('{', r'\{'), ('}', r'\}'), ('~', r'\textasciitilde{}'), ('^', r'\^{}')):
        s = s.replace(a, b)
    s = s.replace('\u00b5s', r'\,$\mu$s').replace('\u03bcs', r'\,$\mu$s')
    s = s.replace('<=', r'$\le$').replace('>=', r'$\ge$')
    return s


def tex(out):
    verdict = {'supported': 'supported', 'overstated': 'overstated', 'wrong': 'wrong'}
    mode = {'ranking': 'ranking', 'regularity': 'regularity', 'significance': 'significance',
            'quantity': 'quantity', 'variability': 'variability'}
    L = [r'\begin{tabular}{@{}rl>{\raggedright\arraybackslash}p{0.095\textwidth}>{\raggedright\arraybackslash}p{0.30\textwidth}>{\raggedright\arraybackslash}p{0.105\textwidth}>{\raggedright\arraybackslash}p{0.275\textwidth}l@{}}',
         r'\toprule',
         r'\# & Ex. & Model & Annotator span (unlisted statement) & Type & Programmatic check against runs & Verdict \\',
         r'\midrule']
    for i, c in enumerate(out['extra_catalog'], 1):
        L.append(f"{i} & {c['expl_id']}.{c['span_index']} & {SHORT[c['model']]} & "
                 f"{tex_escape(c['span'])} & {mode[c['mode']]} & {tex_escape(c['detail'])} & "
                 f"{verdict[c['verdict']]} \\\\")
    L += [r'\bottomrule', r'\end{tabular}']
    return '\n'.join(L) + '\n'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--results', default=HERE / 'results', type=Path)
    ap.add_argument('--round3', default=HERE.parent.parent / 'paper/annotation-round3', type=Path)
    ap.add_argument('--out', type=Path)
    ap.add_argument('--tex', type=Path)
    a = ap.parse_args()
    out = analyse(a.results, a.round3)
    text = json.dumps(out, indent=1, ensure_ascii=False) + '\n'
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(text)
    else:
        print(text, end='')
    if a.tex:
        a.tex.write_text(tex(out))
    t, e, s = out['taxonomy'], out['extra_summary'], out['expanded_sensitivity']
    print(f"taxonomy: {t['spans_total']} spans = {t['match']} match + {t['fragment']} fragment + "
          f"{t['extra']} extra + {t['nonclaim']} nonclaim; expanded coverage {t['expanded_substantive_spans']}/"
          f"{t['substantive_spans']} substantive ({100*t['coverage_of_substantive_spans']:.1f}%)")
    print(f"extras: {e['verdicts']} modes {e['modes']}")
    ev = s['expanded_verified_plus_programmatic']
    print(f"expanded sensitivity: {ev['misstated']}/{ev['n']} = {100*ev['rate']:.1f}% "
          f"(verified original {s['original_verified']['misstated']}/{s['original_verified']['n']})")


if __name__ == '__main__':
    main()
