#!/usr/bin/env python3
"""Stratified proxy--judge divergence over the 358 proxy-scored explanations.

Reads the saved records already used by judge_failure.py and model_crosscheck.py
and asks *where* and *why* the three automatic proxy rules diverge from the
LLM-judge envelope (the four judges of Appendix N):

* where: by perturbation family (prompt robustness, mitigation, textual
  evidence, no-preference), condition, model tier, citation count per answer
  (1--3, 4--5, 6, >=7) and explanation length;
* why: the proxy flags come almost entirely from one syntactic template (a
  quantifier word within 60 characters of a comparator, or "significantly" +
  comparative).  We count the proxy components, the proxy's checkable surface
  forms among non-proxy-flagged items, and group the judge's own quoted
  misstatement text for items only the judge flags (surface-form classes from
  deterministic keyword rules, not verified error types).

The LLM judges are a machine cross-check, not blind human labels; nothing
here is added to the verified counts.  No API call is made.

    python3 proxy_judge_strata.py [--results DIR] [--out JSON]
        [--tex-strata FILE] [--tex-modes FILE]
"""
import argparse
import collections
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import claim_review_agreement as cra  # noqa: E402
import model_crosscheck as mc  # noqa: E402

G1 = 'Gemini-3.1-Flash-Lite'
G35 = 'Gemini-3.5-Flash-Lite'
NL = 'Nemotron-3.5-Lightning'
NN = 'Nemotron-3-Nano-30B-A3B'
JUDGES = [G1, G35, NL, NN]
AS = [G1, G35]
SHORT = {G1: 'G-3.1', G35: 'G-3.5', NL: 'N-Light', NN: 'N-Nano'}
PROXY_KEYS = ('overstated', 'range_errors', 'unsupported_numbers')
SOURCES = [('robustness', 'Prompt robustness'), ('mitigation', 'Mitigation'),
           ('text', 'Text evidence'), ('nopref', 'No-preference')]
TIERS = [('Llama-3.3-70B', 'Llama-70B (open)'),
         (('Qwen3-235B', 'DeepSeek-V3.2', 'Nemotron-3-Ultra-550B'), 'Open >=235B'),
         (('Gemini-3.8-Flash', 'Gemini-3.1-Pro'), 'Gemini frontier')]
QUANT_WORD = re.compile(r'(?:consistently|always|in all (?:the )?(?:retrieval )?runs|'
                        r'across all (?:the )?(?:retrieval )?runs|in every (?:retrieval )?run)', re.I)
SIGNIF = re.compile(r'significantly (?:lower|better|faster|higher|less)\b', re.I)
RANGE_LIKE = re.compile(r'(?:from|between|range\w*(?:\s+from)?|\()\s*~?\s*\d+(?:\.\d+)?[^.;]{0,20}?'
                        r'(?:to|-|\u2013|\u2014|and)\s*~?\s*\d+(?:\.\d+)?', re.I)
DECIMAL = re.compile(r'\d+\.\d+')


def proxy_components(it):
    f = it['proxy_flags']
    return tuple(k for k in PROXY_KEYS if (len(f[k]) if isinstance(f[k], list) else bool(f.get(k))))


def load_judges(results):
    latest = {}
    for line in (results / 'model-crosscheck/records.jsonl').read_text().splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        if r.get('part') == 'explanations' and r.get('status') == 'valid':
            latest[(r['judge'], r['item_id'])] = r['answer']
    return latest


def build_answers(results, items):
    """All 358 valid answers with their distinct-item id and citation count."""
    alias = {}
    for it in items:
        ev_sha = hashlib.sha256(json.dumps(it['evidence'], sort_keys=True).encode()).hexdigest()
        alias[(it['source'], ev_sha, it['explanation'])] = it['id']
    out = []
    specs = [('robustness', 'prompt-robustness', ('model', 'condition', 'seed')),
             ('mitigation', 'mitigation-baseline', ('model', 'condition', 'seed')),
             ('text', 'text-evidence', ('model', 'variant', 'seed')),
             ('nopref', 'text-evidence-nopref', ('model', 'seed'))]
    for source, d, keys in specs:
        for r in mc._records(d, keys):
            if r.get('status') != 'valid' or not isinstance(r.get('answer'), dict):
                continue
            ans, ctx = r['answer'], json.loads(r['prompt'])
            ev_sha = hashlib.sha256(json.dumps(ctx['evidence'], sort_keys=True).encode()).hexdigest()
            iid = alias[(source, ev_sha, ans['explanation'])]
            out.append({'item': iid, 'source': source, 'model': r['model'],
                        'condition': r.get('condition') or r.get('variant'),
                        'n_cited': len(ans['cited_ids']), 'length': len(ans['explanation']),
                        'explanation': ans['explanation']})
    return out


def cohen(flags_a, flags_b):
    po, k = cra.cohen_kappa(flags_a, flags_b)
    return round(po, 3), round(k, 3)


def judge_stats(rows, latest, judge):
    """rows: list of (proxy_flag, item_id).  Returns None when no item is scored by judge."""
    xs = [(bool(p), bool(latest[(judge, i)]['contains_misstatement'])) for p, i in rows
          if (judge, i) in latest]
    if not xs:
        return None
    n = len(xs)
    p = sum(a for a, _ in xs)
    j = sum(b for _, b in xs)
    both = sum(a and b for a, b in xs)
    jo = sum((not a) and b for a, b in xs)
    po_ = sum(a and (not b) for a, b in xs)
    agree, kappa = cohen([a for a, _ in xs], [b for _, b in xs])
    return {'n': n, 'proxy': p, 'proxy_pct': round(100 * p / n), 'judge': j, 'judge_pct': round(100 * j / n),
            'both': both, 'judge_only': jo, 'proxy_only': po_, 'agreement': agree, 'kappa': kappa}


def row(label, group, rows, latest, kind='items'):
    rec = {'stratum': label, 'group': group, 'kind': kind, 'n': len(rows), 'answers': None}
    for j in AS:
        rec[SHORT[j]] = judge_stats(rows, latest, j)
    for j in (NL, NN):
        if any((j, i) in latest for _, i in rows):
            rec[SHORT[j]] = judge_stats(rows, latest, j)
    return rec


# Surface-form classes of the judge's own quoted misstatement text; deterministic
# keyword rules, NOT verified error types.
MODE_RULES = [
    ('completeness', r'incomplete|omits?|cut(s|ting)? off|truncat|garbled|mid-sentence|abrupt|'
                     r'missing|does not finish|ends '),
    ('significance', r'significan'),
    ('quantifier', r'consisten|always|every|across all|all (?:the )?(?:retrieval )?runs?|all \d+|'
                   r'entire|universally|never|each block|all blocks|all config'),
    ('table_or_source', r'training[ -]?(?:table|summary)|training mean|training value|training time|'
                        r'attribut|wrong source|second[- ]lowest|lowest mean|misreport|not a retrieval|'
                        r'table value|training measurement'),
    ('value_or_range', r'\brange\b|maximum|minimum|\bmax\b|\bmin\b|highest|lowest value|exceed|above|'
                       r'below|out of|stated as|should be|value of|values (?:as|include|are)|actual|ranging'),
    ('comparison', r'lowest|higher|lower|outperform|better|comparison|ordering|beats|worse|best|'
                   r'single run|single best|not the best'),
]


def mode_of(answer):
    text = ' '.join(answer.get('misstatements') or []).strip()
    if not text:
        text = (answer.get('reason') or '').strip()
    t = text.lower()
    for name, rx in MODE_RULES:
        if re.search(rx, t):
            return name
    return 'other'


def analyse(results):
    results = Path(results)
    old_res = mc.RES
    mc.RES = results
    try:
        items, counts = mc.explanation_items()
        latest = load_judges(results)
        answers = build_answers(results, items)
    finally:
        mc.RES = old_res
    by_id = {it['id']: it for it in items}
    item_rows = [(it['proxy_flag'], it['id']) for it in items]
    ans_rows = [(by_id[a['item']]['proxy_flag'], a['item']) for a in answers]

    # judge coverage
    coverage = {'items': len(items), 'answers': len(answers), 'by_source': counts,
                'judge_items': {SHORT[j]: sum(1 for it in items if (j, it['id']) in latest) for j in JUDGES},
                'judge_answers': {SHORT[j]: sum(1 for a in answers if (j, a['item']) in latest) for j in JUDGES}}
    quadrants = {}
    for j in JUDGES:
        q = collections.Counter()
        for it in items:
            a = latest.get((j, it['id']))
            if a:
                q[(bool(it['proxy_flag']), bool(a['contains_misstatement']))] += 1
        quadrants[SHORT[j]] = {'both': q[(True, True)], 'judge_only': q[(False, True)],
                               'proxy_only': q[(True, False)], 'neither': q[(False, False)]}
    comp = collections.Counter(proxy_components(it) for it in items if it['proxy_flag'])
    proxy_components_out = {
        'total_flagged': sum(comp.values()),
        'overstated_only': comp[('overstated',)],
        'with_overstated': sum(n for k, n in comp.items() if 'overstated' in k),
        'range_or_number_only': sum(n for k, n in comp.items() if 'overstated' not in k),
        'by_source': {s: sum(1 for it in items if it['source'] == s and it['proxy_flag']) for s, _ in SOURCES},
        'combinations': {'+'.join(k) if k else 'none': n for k, n in sorted(comp.items())},
    }

    strata = {'source': [], 'condition': [], 'tier': [], 'citations': [], 'length': []}
    for s, label in SOURCES:
        rows = [(it['proxy_flag'], it['id']) for it in items if it['source'] == s]
        r = row(label, 'source', rows, latest)
        r['answers'] = sum(it['answers'] for it in items if it['source'] == s)
        strata['source'].append(r)
    for cond in sorted({it['condition'] for it in items}):
        rows = [(it['proxy_flag'], it['id']) for it in items if it['condition'] == cond]
        r = row(cond, 'condition', rows, latest)
        r['answers'] = sum(it['answers'] for it in items if it['condition'] == cond)
        strata['condition'].append(r)
    for members, label in TIERS:
        ms = {members} if isinstance(members, str) else set(members)
        rows = [(it['proxy_flag'], it['id']) for it in items
                if (it['model'] in ms or any(m in ms for m in it['models']))]
        r = row(label, 'tier', rows, latest)
        r['answers'] = sum(1 for a in answers if a['model'] in ms)
        strata['tier'].append(r)
    for lo, hi, label in ((1, 3, '1--3'), (4, 5, '4--5'), (6, 6, '6'), (7, 99, '>=7')):
        rows = [(by_id[a['item']]['proxy_flag'], a['item']) for a in answers if lo <= a['n_cited'] <= hi]
        r = row(f'{label} citations', 'citations', rows, latest, kind='answers')
        r['answers'] = len(rows)
        strata['citations'].append(r)
    for lo, hi, label in ((0, 300, '<=300'), (301, 400, '301--400'), (401, 99999, '>400')):
        rows = [(it['proxy_flag'], it['id']) for it in items if lo <= len(it['explanation']) <= hi]
        r = row(f'{label} chars', 'length', rows, latest)
        r['answers'] = sum(it['answers'] for it in items if lo <= len(it['explanation']) <= hi)
        strata['length'].append(r)

    # what the proxy can see vs what the judge flags
    syntax_gap = {}
    for name, rx in (('quantifier_word', QUANT_WORD), ('significance', SIGNIF),
                     ('range_like', RANGE_LIKE), ('decimal', DECIMAL)):
        sub = [it for it in items if not it['proxy_flag'] and rx.search(it['explanation'])]
        fl = sum(bool(latest[(G1, it['id'])]['contains_misstatement']) for it in sub)
        syntax_gap[name] = {'non_proxy_items': len(sub), 'judge_flagged': fl,
                            'pct': round(100 * fl / len(sub)) if sub else None}
    jo = [it for it in items if latest[(G1, it['id'])]['contains_misstatement'] and not it['proxy_flag']]
    jo_modes = collections.Counter(mode_of(latest[(G1, it['id'])]) for it in jo)
    jo_by_source = {s: dict(collections.Counter(mode_of(latest[(G1, it['id'])]) for it in jo
                                                if it['source'] == s)) for s, _ in SOURCES}
    # quoted statement mode on every G1-flagged item (both + judge-only) for reference
    all_modes = collections.Counter(mode_of(latest[(G1, it['id'])]) for it in items
                                    if latest[(G1, it['id'])]['contains_misstatement'])
    po = [it for it in items if it['proxy_flag'] and not latest[(G1, it['id'])]['contains_misstatement']]
    proxy_only_info = {'n': len(po),
                       'by_source': dict(collections.Counter(it['source'] for it in po)),
                       'overstated_only': sum(proxy_components(it) == ('overstated',) for it in po)}

    return {'scope': 'saved multi-LLM cross-check records only; machine cross-validation, not human labels',
            'coverage': coverage, 'quadrants': quadrants, 'proxy_components': proxy_components_out,
            'strata': strata, 'syntax_gap': syntax_gap,
            'judge_only': {'n': len(jo), 'modes': dict(jo_modes), 'by_source': jo_by_source},
            'all_judge_flagged_modes': dict(all_modes), 'proxy_only': proxy_only_info}


def pct(d):
    return '--' if d is None else f"{d['proxy_pct']}/{d['judge_pct']}"


def tex_strata(out):
    L = [r'\begin{tabular}{@{}lrrrrrrrr@{}}', r'\toprule',
         r'Stratum & Items & Ans. & Proxy & G-3.1 & G-3.5 & $\kappa$ & J-only & P-only \\',
         r'\midrule']

    def emit(r):
        g, h = r.get('G-3.1'), r.get('G-3.5')
        if g is None:
            return
        items = '--' if r['kind'] == 'answers' else str(r['n'])
        ans = r['answers'] if r.get('answers') is not None else '--'
        g35 = f"{h['judge']}/{h['n']}" if h else '--'
        L.append(f"{r['stratum'].replace('>=', r'$\geq$').replace('<=', r'$\leq$')} & {items} & {ans} & {g['proxy']} ({g['proxy_pct']}\\%) & "
                 f"{g['judge']} ({g['judge_pct']}\\%) & {g35} & {g['kappa']:.2f} & "
                 f"{g['judge_only']} & {g['proxy_only']} \\\\")

    def head(t):
        L.append(f"\\multicolumn{{9}}{{@{{}}l}}{{\\textit{{{t}}}}} \\\\")
    head('Perturbation family (items)')
    for r in out['strata']['source']:
        emit(r)
    head('Model tier (items)')
    for r in out['strata']['tier']:
        emit(r)
    head('Citations per answer (answers)')
    for r in out['strata']['citations']:
        emit(r)
    head('Explanation length (items)')
    for r in out['strata']['length']:
        emit(r)
    L += [r'\bottomrule', r'\end{tabular}']
    return '\n'.join(L) + '\n'


def tex_modes(out):
    order = ['quantifier', 'table_or_source', 'value_or_range', 'comparison', 'significance',
             'completeness', 'other']
    label = {'quantifier': 'Quantifier/regularity wording', 'table_or_source': 'Training table / source claim',
             'value_or_range': 'Value, range or extremum', 'comparison': 'Comparison or ordering',
             'significance': 'Significance wording', 'completeness': 'Incomplete output / omitted values',
             'other': 'Other / unparsed quote'}
    covered = {'quantifier': 'quantifier regex', 'table_or_source': 'none',
               'value_or_range': 'range regex (part)', 'comparison': 'none',
               'significance': 'significance regex', 'completeness': 'none', 'other': 'none'}
    bs = out['judge_only']['by_source']
    L = [r'\begin{tabular}{@{}lrrrrrl@{}}', r'\toprule',
         r'Judge-quoted statement & All & Rob. & Mit. & Text & No-pref. & Proxy rule \\',
         r'\midrule']
    for k in order:
        vals = [out['judge_only']['modes'].get(k, 0)] + [bs[s].get(k, 0) for s, _ in SOURCES]
        L.append(f"{label[k]} & " + ' & '.join(str(v) for v in vals) +
                 f" & {covered[k]} \\\\")
    L.append(r'\midrule')
    tot = [out['judge_only']['n']] + [sum(bs[s].values()) for s, _ in SOURCES]
    L.append('All judge-only & ' + ' & '.join(str(v) for v in tot) + r' & \\')
    L += [r'\bottomrule', r'\end{tabular}']
    return '\n'.join(L) + '\n'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--results', default=HERE / 'results', type=Path)
    ap.add_argument('--out', type=Path)
    ap.add_argument('--tex-strata', type=Path)
    ap.add_argument('--tex-modes', type=Path)
    a = ap.parse_args()
    out = analyse(a.results)
    text = json.dumps(out, indent=1, ensure_ascii=False) + '\n'
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(text)
    else:
        print(text, end='')
    if a.tex_strata:
        a.tex_strata.write_text(tex_strata(out))
    if a.tex_modes:
        a.tex_modes.write_text(tex_modes(out))
    q = out['quadrants']['G-3.1']
    print(f"G-3.1 vs proxy: both {q['both']}, judge-only {q['judge_only']}, proxy-only {q['proxy_only']}, "
          f"neither {q['neither']}; judge-only modes {out['judge_only']['modes']}")
    for r in out['strata']['source'] + out['strata']['tier'] + out['strata']['citations'] + out['strata']['length']:
        g = r.get('G-3.1')
        print(f"  {r['stratum']}: n={r['n']} proxy={g['proxy']} judge={g['judge']} kappa={g['kappa']} "
              f"jo={g['judge_only']} po={g['proxy_only']}")


if __name__ == '__main__':
    main()
