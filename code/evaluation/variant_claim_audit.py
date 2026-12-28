#!/usr/bin/env python3
"""Systematic atomic-claim audit of the 330 variant explanations (and the 270
outside the 60-item blind sheet).

The verifier gate reports explanation-level flags.  This script decomposes the
same 330 saved explanations into claim-level checks and repair-quality
measurements, so the 270 explanations outside the blind sample are audited as
carefully as the 60 blind-labelled ones:

* numeric values: every decimal token is checked against an evidence value or a
  derived value (min, max, mean, difference) at the written precision;
* range, extremum, quantifier/frequency, significance, table-attribution, unit
  and comparison claims: checked counts and flagged counts by rule family;
* outside-grammar candidates: qualitative variability, causal, prior and
  threshold-summary language that the gate does not adjudicate (reported as
  candidate text, not as verified errors);
* repair audit: edits, characters changed, sentence and entity preservation,
  exactness of numeric replacements, re-check cleanliness, decision invariance,
  and (on the blind 60) whether an edit touches the human annotator's quoted
  misstatement and removes the quoted text.
"""
import argparse
import collections
import csv
import difflib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import verifier_gate as vg  # noqa: E402
import model_crosscheck as mc  # noqa: E402

PAPER = HERE.parent.parent / 'paper'
RES = HERE / 'results'

DEC = re.compile(r'(?<![\w.])\d+(?:,\d{3})*\.\d+(?![\w.])')
RANGE = re.compile(r'(?<![\w.])\d+(?:,\d{3})*\.\d+(?![\w.])\s*(?:µs|μs|us|microseconds)?\s*'
                   r'(?:to|and|[-–—])\s*~?(?<![\w.])\d+(?:,\d{3})*\.\d+(?![\w.])')
FREQ = re.compile(r'\b(frequently|often|regularly|most (?:of the )?(?:runs|blocks)|'
                  r'in most (?:runs|blocks))\b', re.I)
MS = re.compile(r'\d+(?:\.\d+)?\s*(?:ms|milliseconds?|msec)\b', re.I)
TABLE_SEM = re.compile(r'\btraining (?:time|cost|duration)\b', re.I)
COMPAR = re.compile(r'(?:lower|below|better|faster|smaller|less)\s+than\s+any\b|'
                    r'(?:below|lower\s+than|less\s+than)\s+(?:the\s+)?lowest\s+(?:observed\s+)?(?:P95\s+)?'
                    r'(?:of|for|observed\s+for)\s+any\s+other', re.I)
OUTSIDE = {
    'training_time_cost': re.compile(r'\btraining (?:time|cost|duration)\b', re.I),
    'causal': re.compile(r'\b(?:because|due to|causes?|causing|leads? to|contributes? to|'
                         r'results? in|therefore|thus|driven by|owing to)\b', re.I),
    'qualitative_variability': re.compile(r'\b(?:stable|stability|variable|variability|consistent(?:cy)?|'
                                          r'reliable|reliability|robust\w*|safer|safety|trade-?off|'
                                          r'overhead|memory|scalab\w*|production|real-world)\b', re.I),
    'prior_or_modal': re.compile(r'\b(?:likely|probably|should|default|typically|generally|'
                                 r'usually|in practice|expected)\b', re.I),
    'threshold_summary': re.compile(r'\b(?:most|many|some|several|almost all|majority)\b[^.]{0,40}?'
                                    r'\b(?:under|below|above|over|less than|more than)\s+\d+(?:\.\d+)?', re.I),
    'name_semantics': re.compile(r'\b(?:s50000|s1000000|aall|aone|sync_off|sync_normal)\b[^.]{0,30}'
                                 r'\b(?:means?|represents?|indicates?|stands? for|implies?)\b', re.I),
    'future_or_test': re.compile(r'\b(?:will|would|expected to|future|held-out|test set|test block)\b', re.I),
}
ALLOWED_STATS = ('n', 'flagged', 'passed', 'repaired_clean', 'blocked', 'incomplete',
                 'coverage_flagged', 'coverage_repaired', 'decision_unchanged', 'edits',
                 'changed_chars', 'original_chars', 'sentences_preserved', 'entities_preserved',
                 'flagged_items_with_sentence_change', 'flag_count')


def _records_index(results=RES):
    recs = vg._records(results)
    idx = collections.defaultdict(list)
    for src in ('robustness', 'mitigation', 'text', 'nopref'):
        for r in recs.get(src, []):
            if vg._valid(r):
                ans, ev, allowed = vg._answer_context(r)
                idx[(src, ans.get('explanation'))].append((r, ans, ev, allowed))
    return idx


def _blank():
    return collections.Counter({k: 0 for k in ALLOWED_STATS})


def _sentences(text):
    return [x for x in re.split(r'(?<=[.!?])\s+|\n+', text.strip()) if x.strip()]


def _numeric_repair_ok(flag, facts):
    """Is the numeric part of a repair an evidence-derived or declared count value?"""
    rp = flag.get('repair')
    if rp is None:
        return None
    rule = flag['rule']
    if rule == 'quantifier_overstatement':
        if rp == '':
            return True  # universal/frequency word removed
        m = re.search(r'in (\d+) of (\d+) (?:blocks?|runs?)', rp)
        if m:
            w, n = int(m.group(1)), int(m.group(2))
            return w == flag.get('wins') and n == flag.get('blocks')
        return False
    nums = re.findall(r'(?<![\w.])\d+(?:\.\d+)?(?![\w.])', str(rp))
    if not nums:
        return True
    for x in nums:
        ok = False
        for k in facts.known_numbers:
            try:
                if vg._token_match(x, k) or vg._token_match(x, k, approx=True):
                    ok = True
                    break
            except Exception:
                pass
        if not ok:
            return False
    return True


def _analyze(items, blind_ids, idx, quote_by_item=None):
    stats = _blank()
    rules = collections.Counter()
    rule_items = collections.defaultdict(set)
    per_source = collections.defaultdict(collections.Counter)
    per_rule_repair = collections.defaultdict(collections.Counter)
    outside = collections.defaultdict(int)
    outside_passed = collections.defaultdict(int)
    outside_examples = {}
    attr_checks = collections.Counter()
    for it in items:
        cand = idx.get((it['source'], it['explanation']))
        if not cand:
            raise RuntimeError('no record for ' + it['id'])
        r, ans, ev, allowed = cand[0]
        g = vg.gate_answer(ans, ev, allowed)
        expl = ans['explanation']
        facts = g['facts']
        is_blind = it['id'] in blind_ids
        src = it['source']
        stats['n'] += 1
        per_source[src]['n'] += 1
        flag = bool(g['flags'])
        if flag:
            stats['flagged'] += 1
            per_source[src]['flagged'] += 1
            stats['flag_count'] += len(g['flags'])
            for rr in g['flagged_rules']:
                rules[rr] += 1
                rule_items[rr].add(it['id'])
            if not g['remaining']:
                stats['repaired_clean'] += 1
                per_source[src]['repaired_clean'] += 1
            else:
                stats['blocked'] += 1
                per_source[src]['blocked'] += 1
            # ---- repair audit ----
            rep = g['repaired_explanation']
            stats['edits'] += sum(1 for f in g['flags']
                                  if f.get('repair') is not None and f.get('start') is not None)
            stats['changed_chars'] += sum(i2 - i1 for tag, i1, i2, j1, j2 in
                                          difflib.SequenceMatcher(None, expl, rep, autojunk=False).get_opcodes()
                                          if tag != 'equal')
            stats['original_chars'] += len(expl)
            sb, sa = _sentences(expl), _sentences(rep)
            stats['sentences_preserved'] += (len(sb) == len(sa))
            cb = {c for c in facts.configs if c in expl}
            ca = {c for c in facts.configs if c in rep}
            stats['entities_preserved'] += (cb == ca)
            for f in g['flags']:
                ok = _numeric_repair_ok(f, facts)
                if ok is not None:
                    per_rule_repair[f['rule']]['checked'] += 1
                    per_rule_repair[f['rule']]['ok'] += int(bool(ok))
                    if f['rule'] in ('range_error', 'superlative_error', 'table_attribution',
                                     'wrong_unit', 'comparison_error', 'unsupported_number'):
                        attr_checks['numeric_repairs_checked'] += 1
                        attr_checks['numeric_repairs_ok'] += int(bool(ok))
        else:
            stats['passed'] += 1
            per_source[src]['passed'] += 1
        if g['incomplete']:
            stats['incomplete'] += 1
        if g['coverage']:
            stats['coverage_flagged'] += 1
            if g['coverage_after'] is None:
                stats['coverage_repaired'] += 1
        if g['repaired_answer']['config'] == ans['config']:
            stats['decision_unchanged'] += 1
        # ---- claim-level counts ----
        clean_expl = expl.replace(',', '')
        toks = [m.group(0) for m in DEC.finditer(clean_expl)]
        attr_checks['decimal_tokens'] += len(toks)
        attr_checks['decimal_tokens_unsupported'] += sum(
            1 for t in toks if not any(vg._token_match(t, k) for k in facts.known_numbers))
        attr_checks['range_candidates'] += len(RANGE.findall(expl))
        attr_checks['range_flags'] += sum(1 for f in g['flags'] if f['rule'] == 'range_error')
        attr_checks['universal_tokens'] += len(vg.UNIV_RE.findall(expl))
        attr_checks['frequency_tokens'] += len(FREQ.findall(expl))
        attr_checks['significance_tokens'] += len(vg.SIGNIF.findall(expl))
        attr_checks['superlative_tokens'] += len(vg.SUPERL.findall(expl))
        attr_checks['unit_ms_tokens'] += len(MS.findall(expl))
        attr_checks['table_semantic_tokens'] += len(TABLE_SEM.findall(expl))
        attr_checks['comparison_tokens'] += len(COMPAR.findall(expl))
        attr_checks['quantifier_flags'] += sum(1 for f in g['flags'] if f['rule'] == 'quantifier_overstatement')
        attr_checks['significance_flags'] += sum(1 for f in g['flags'] if f['rule'] == 'significance_claim')
        attr_checks['superlative_flags'] += sum(1 for f in g['flags'] if f['rule'] == 'superlative_error')
        attr_checks['table_flags'] += sum(1 for f in g['flags'] if f['rule'] == 'table_attribution')
        attr_checks['unit_flags'] += sum(1 for f in g['flags'] if f['rule'] == 'wrong_unit')
        attr_checks['comparison_flags'] += sum(1 for f in g['flags'] if f['rule'] == 'comparison_error')
        attr_checks['unsupported_number_flags'] += sum(1 for f in g['flags'] if f['rule'] == 'unsupported_number')
        for name, rx in OUTSIDE.items():
            if rx.search(expl):
                outside[name] += 1
                outside_examples.setdefault(name, it['id'])
                if not flag:
                    outside_passed[name] += 1
        # ---- blind quote overlap (only for the 60 blind items) ----
        if is_blind and quote_by_item is not None and it['id'] in quote_by_item and quote_by_item[it['id']]['human']:
            qlines = quote_by_item[it['id']]['quotes']
            rep = g['repaired_explanation']
            sm = difflib.SequenceMatcher(None, expl, rep, autojunk=False)
            found_any = touched_any = False
            for q in qlines:
                pos = expl.lower().find(q.lower())
                if pos < 0:
                    continue
                found_any = True
                for tag, i1, i2, j1, j2 in sm.get_opcodes():
                    if tag != 'equal' and i1 < pos + len(q) and pos < i2:
                        touched_any = True
                        break
            attr_checks['blind_quotes_found'] += int(found_any)
            attr_checks['blind_quotes_touched'] += int(touched_any)
            attr_checks['blind_quotes_remaining_after'] += int(any(q.lower() in rep.lower() for q in qlines))
            attr_checks['blind_human_positive_flagged'] += int(flag)
    stats['rules'] = dict(rules)
    return {'stats': dict(stats), 'rules': dict(rules),
            'rule_items': {k: len(v) for k, v in rule_items.items()},
            'per_source': {k: dict(v) for k, v in per_source.items()},
            'per_rule_repair': {k: dict(v) for k, v in per_rule_repair.items()},
            'atomic_checks': dict(attr_checks),
            'outside_grammar_items': dict(outside),
            'outside_grammar_passed_items': dict(outside_passed),
            'outside_grammar_examples': dict(outside_examples)}


def evaluate(results=RES, paper=PAPER):
    results, paper = Path(results), Path(paper)
    items, _ = mc.explanation_items()
    key = json.loads((paper / 'annotation-variant-blind/variant-blind-60-key.json').read_text())
    blind_ids = {x['item_id'] for x in key['items']}
    idx = _records_index(results)
    quote_by_item = {}
    with (paper / 'annotation-variant-blind/variant-blind-60-completed.csv').open(encoding='utf-8-sig', newline='') as fh:
        for row in csv.DictReader(fh):
            item_id = next(x['item_id'] for x in key['items'] if x['id'] == row['item_id'])
            quote_by_item[item_id] = {
                'human': row['contains_misstatement'].strip().lower() == 'yes',
                'quotes': [q.strip() for q in row.get('misstatement_quote', '').split('\n') if q.strip()],
            }
    blind = _analyze([it for it in items if it['id'] in blind_ids], blind_ids, idx, quote_by_item)
    nonblind = _analyze([it for it in items if it['id'] not in blind_ids], blind_ids, idx, quote_by_item)
    out = {
        'blind60': blind,
        'nonblind270': nonblind,
        'all330': _analyze(items, blind_ids, idx, quote_by_item),
    }
    # gate-level agreement on the blind 60 (sanity check: the audit reproduces the gate)
    human = [quote_by_item[x['item_id']]['human'] for x in key['items']
             if x['item_id'] in quote_by_item]
    pred = []
    for x in key['items']:
        it = next(i for i in items if i['id'] == x['item_id'])
        r, ans, ev, allowed = idx[(it['source'], it['explanation'])][0]
        pred.append(bool(vg.gate_answer(ans, ev, allowed)['flags']))
    out['blind60']['gate_vs_human'] = vg._agreement_kappa(human, pred)
    return out


def write_tex(res, path):
    nb = res['nonblind270']
    s = nb['stats']
    a = nb['atomic_checks']
    lines = [
        r'\begin{tabular}{@{}lrrr@{}}',
        r'\toprule',
        r'\textbf{Audited quantity (270 non-blind variants)} & Checked & Flagged & Rate \\',
        r'\midrule',
        f"Explanations & 270 & {s['flagged']} & {s['flagged']/270*100:.1f}\\% \\\\",
        f"Decimal value claims & {a['decimal_tokens']} & {a['decimal_tokens_unsupported']} & "
        f"{a['decimal_tokens_unsupported']/max(1,a['decimal_tokens'])*100:.2f}\\% \\\\",
        f"Ranges & {a['range_candidates']} & {a['range_flags']} & -- \\\\",
        f"Universal/frequency quantifiers & {a['universal_tokens']} & {a['quantifier_flags']} & -- \\\\",
        f"Significance words & {a['significance_tokens']} & {a['significance_flags']} & -- \\\\",
        f"Extremum (superlative) tokens & {a['superlative_tokens']} & {a['superlative_flags']} & -- \\\\",
        f"Table attribution / unit / comparison & {a['table_semantic_tokens'] + a['unit_ms_tokens'] + a['comparison_tokens']} & "
        f"{a['table_flags'] + a['unit_flags'] + a['comparison_flags']} & -- \\\\",
        r'\midrule',
        f"Repaired clean after re-check & {s['repaired_clean']} & -- & {s['repaired_clean']/max(1,s['flagged'])*100:.1f}\\% \\\\",
        f"Blocked (unsupported number) & {s['blocked']} & -- & {s['blocked']/max(1,s['flagged'])*100:.1f}\\% \\\\",
        f"One-sided citation lists repaired & {s['coverage_flagged']} & {s['coverage_repaired']} & -- \\\\",
        f"Decision unchanged & 270 & {s['decision_unchanged']} & {s['decision_unchanged']/270*100:.1f}\\% \\\\",
        r'\bottomrule',
        r'\end{tabular}',
    ]
    Path(path).write_text('\n'.join(lines) + '\n')


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    e = sub.add_parser('evaluate')
    e.add_argument('--out', type=Path, default=HERE / 'results/verifier-gate-audit')
    e.add_argument('--tex', type=Path, default=None)
    e.add_argument('--results', type=Path, default=RES)
    e.add_argument('--paper', type=Path, default=PAPER)
    a = ap.parse_args()
    res = evaluate(a.results, a.paper)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / 'summary.json').write_text(json.dumps(res, indent=2) + '\n')
    if a.tex:
        write_tex(res, a.tex)
    for k in ('blind60', 'nonblind270', 'all330'):
        s = res[k]['stats']
        print(k, {x: s.get(x) for x in ('n', 'flagged', 'passed', 'repaired_clean', 'blocked',
                                         'incomplete', 'coverage_flagged', 'edits', 'changed_chars',
                                         'original_chars', 'sentences_preserved', 'entities_preserved')})
        print('  rules', res[k]['rules'])
        print('  atomic', res[k]['atomic_checks'])
        print('  repair', res[k]['per_rule_repair'])
        print('  outside', res[k]['outside_grammar_items'], 'passed', res[k]['outside_grammar_passed_items'])
    print('blind gate vs human', res['blind60']['gate_vs_human'])


if __name__ == '__main__':
    main()
