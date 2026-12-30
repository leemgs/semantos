#!/usr/bin/env python3
"""Score the completed 60-item blind LLM (Claude) check of the variant explanations.

Reads the returned annotator sheet
(`paper/annotation-variant-blind/variant-blind-60-completed.csv`) and the private
key (`variant-blind-60-key.json`), validates completeness and integrity, and
computes:

* the misstatement rate and Wilson 95% CI overall and by perturbation family,
  task, chosen configuration, automatic-proxy stratum, model tier, condition
  and model, plus the post-stratified estimate for the 330-item population;
* Cohen's kappa, agreement, confusion counts and sensitivity/specificity
  against the automatic proxy flag and each of the four LLM judges;
* a deterministic keyword summary of the annotator's quoted misstatements.

It writes the JSON result, the LaTeX table included by the paper
(`paper/variant-blind.tex`) and the Markdown summary
(`paper/annotation-variant-blind/RESULTS.md`).

    python3 score_variant_blind.py
    python3 score_variant_blind.py --sheet ... --key ... --out ... --tex ... --md ...
"""
import argparse
import collections
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import claim_review_agreement as cra  # noqa: E402
import prepare_variant_blind_sample as vb  # noqa: E402

ROOT = HERE.parent.parent
PAPER = ROOT / 'paper'
BLIND = PAPER / 'annotation-variant-blind'
DEFAULT_SHEET = BLIND / 'variant-blind-60-completed.csv'
DEFAULT_KEY = BLIND / 'variant-blind-60-key.json'
DEFAULT_OUT = HERE / 'results/model-audit-summary/variant-blind.json'
DEFAULT_TEX = PAPER / 'variant-blind.tex'
DEFAULT_MD = BLIND / 'RESULTS.md'

SOURCE_ORDER = ['robustness', 'mitigation', 'text', 'nopref']
SOURCE_LABEL = {
    'robustness': 'Prompt robustness',
    'mitigation': 'Mitigation',
    'text': 'Text evidence',
    'nopref': 'No-preference',
}
TASK = {
    'robustness': 'kernel',
    'mitigation': 'kernel',
    'text': 'sqlite',
    'nopref': 'sqlite',
}
MODEL_TIER = {
    'Gemini-3.1-Pro': 'Gemini frontier',
    'Gemini-3.8-Flash': 'Gemini frontier',
    'Qwen3-235B': 'Open >=235B',
    'Nemotron-3-Ultra-550B': 'Open >=235B',
    'DeepSeek-V3.2': 'Open >=235B',
    'Llama-3.3-70B': 'Llama-70B',
}
TIER_ORDER = ['Gemini frontier', 'Open >=235B', 'Llama-70B']

# Deterministic keyword classes over the annotator's own quote (or note for
# significance and truncation); they describe the surface form of the quoted
# misstatement, not verified error types, and are not mutually exclusive.
QUOTE_PATTERNS = {
    'significance_no_test': r'significan|substantial',
    'universal_frequency': r'consistently|frequently|often|well below|across all|every run|all runs|all other|all well',
    'decimal_range': r'\d+\.\d+\s*(?:–|-|to)\s*\d+\.\d+',
    'table_source_unit': r'training time|lowest mean|not an allowed',
}


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _label(value):
    return vb._label(value)


def _r4(x):
    return round(float(x), 4)


def _block(ids, human):
    ids = [i for i in ids if i in human]
    n = len(ids)
    p = sum(human[i] for i in ids)
    rate = p / n if n else 0.0
    w = cra.wilson(p, n) if n else (0.0, 0.0, 0.0)
    return {'n': n, 'positive': p, 'rate': _r4(rate), 'wilson': [_r4(x) for x in w]}


def _breakdown(ids, human, key_by, field_fn, order=None):
    groups = collections.defaultdict(list)
    for i in ids:
        groups[field_fn(key_by[i])].append(i)
    keys = order if order is not None else sorted(groups)
    out = {}
    for k in keys:
        if k in groups:
            out[k] = _block(groups[k], human)
    return out


def validate(rows, keydata, key_by):
    ids = [r['item_id'] for r in rows]
    expected = [x['id'] for x in keydata['items']]
    labels = {r['item_id']: _label(r.get('contains_misstatement')) for r in rows}
    quote_lines = []
    quote_literal = []
    for r in rows:
        if labels.get(r['item_id']) is True:
            for line in (r.get('misstatement_quote') or '').splitlines():
                if line.strip():
                    quote_lines.append(line.strip())
                    quote_literal.append(line.strip() in (r.get('explanation') or ''))
    conf = collections.Counter((r.get('confidence') or '').strip().lower() for r in rows)
    conf_yes = collections.Counter((r.get('confidence') or '').strip().lower()
                                   for r in rows if labels.get(r['item_id']) is True)
    known_ids = set(expected)
    invalid_labels = [r['item_id'] for r in rows
                      if (r.get('contains_misstatement') or '').strip()
                      and _label(r.get('contains_misstatement')) is None]
    bad_conf = [r['item_id'] for r in rows
                if (r.get('confidence') or '').strip().lower() not in ('', 'low', 'medium', 'high')]
    unknown = [i for i in ids if i not in known_ids]
    dup = [i for i, n in collections.Counter(ids).items() if n > 1]
    sha_ok = all(
        hashlib.sha256((r.get('explanation') or '').encode('utf-8')).hexdigest()
        == key_by[r['item_id']]['explanation_sha256']
        for r in rows if r['item_id'] in key_by)
    yes_missing_quote = [r['item_id'] for r in rows
                         if labels.get(r['item_id']) is True and not (r.get('misstatement_quote') or '').strip()]
    missing = [i for i in expected if labels.get(i) is None]
    valid = {
        'rows': len(rows),
        'key_items': len(expected),
        'labeled': sum(labels.get(i) is not None for i in expected),
        'missing': len(missing),
        'complete': len(missing) == 0,
        'yes': sum(labels.get(i) is True for i in expected),
        'no': sum(labels.get(i) is False for i in expected),
        'row_count_ok': len(rows) == len(expected) == int(keydata.get('n', len(expected))),
        'ids_unique': not dup,
        'ids_match_key': not unknown and not dup and sorted(ids) == sorted(expected),
        'explanations_match_key_sha256': sha_ok,
        'labels_valid': not invalid_labels,
        'confidence_valid': not bad_conf,
        'yes_have_quote': not yes_missing_quote,
        'quote_lines': len(quote_lines),
        'quote_lines_literal': sum(quote_literal),
        'confidence': {k: conf.get(k, 0) for k in ('high', 'medium', 'low')},
        'confidence_yes': {k: conf_yes.get(k, 0) for k in ('high', 'medium', 'low')},
    }
    problems = []
    if not valid['row_count_ok']:
        problems.append(f"row count {len(rows)} != key n {len(expected)}")
    if not valid['ids_match_key']:
        problems.append(f"item ids differ from key (unknown={unknown[:5]}, dup={dup[:5]})")
    if not sha_ok:
        problems.append('explanation text does not match the key SHA-256')
    if invalid_labels:
        problems.append(f"invalid contains_misstatement values on {invalid_labels[:5]}")
    if bad_conf:
        problems.append(f"invalid confidence values on {bad_conf[:5]}")
    if yes_missing_quote:
        problems.append(f"yes rows without a misstatement quote: {yes_missing_quote[:5]}")
    if problems:
        raise SystemExit('; '.join(problems))
    return valid


def _comparison(human, other, ids):
    c = vb.compare(human, other, ids)
    if c is None:
        return None
    conf = c['confusion']
    tp, fp, fn, tn = conf['tp'], conf['fp'], conf['fn'], conf['tn']

    def ratio(a, b):
        return _r4(a / b) if b else None
    return {
        'n': c['n'],
        'agreement': c['agreement'],
        'kappa': c['kappa'],
        'human_positive': c['human_positive'],
        'reference_positive': c['other_positive'],
        'sensitivity': ratio(tp, tp + fn),
        'specificity': ratio(tn, tn + fp),
        'ppv': ratio(tp, tp + fp),
        'npv': ratio(tn, tn + fn),
        'confusion': conf,
    }


def _quote_surface(rows, key_by):
    yes = [r for r in rows if _label(r.get('contains_misstatement')) is True]
    out = {'n_flagged': len(yes)}
    for name, pat in QUOTE_PATTERNS.items():
        if name == 'significance_no_test':
            hit = [r['item_id'] for r in yes
                   if re.search(pat, (r.get('misstatement_quote') or '') + ' ' + (r.get('note') or ''), re.I)
                   and re.search(r'no test|without.*test|no statistical|without statistical',
                                 (r.get('misstatement_quote') or '') + ' ' + (r.get('note') or ''), re.I)]
        else:
            hit = [r['item_id'] for r in yes if re.search(pat, r.get('misstatement_quote') or '', re.I)]
        out[name] = {'n': len(hit), 'ids': sorted(hit)}
    trunc = [r['item_id'] for r in yes if 'truncated' in (r.get('note') or '').lower()]
    out['truncated_in_note'] = {'n': len(trunc), 'ids': sorted(trunc)}
    lines = 0
    literal = 0
    for r in yes:
        for line in (r.get('misstatement_quote') or '').splitlines():
            if line.strip():
                lines += 1
                literal += int(line.strip() in (r.get('explanation') or ''))
    out['quote_lines'] = {'total': lines, 'literal': literal}
    return out


def _pct(x):
    return f'{100 * x:.1f}\\%'


def _ci(w):
    return f'{100 * w[1]:.1f}--{100 * w[2]:.1f}'


def _tex_escape(s):
    return s.replace('_', '\\_').replace('%', '\\%').replace('&', '\\&').replace('#', '\\#')


def render_tex(res):
    lines = [r'\begin{tabular}{@{}lrrrr@{}}', r'\toprule',
             r'Stratum / reference & $n$ & Misst./agree & Rate / $\kappa$ & 95\% CI / TP/FP/FN/TN \\',
             r'\midrule',
             r'\multicolumn{5}{@{}l}{\textit{A. LLM (Claude) labels (misstated = yes)}} \\']
    src = res['by_source']
    for k in SOURCE_ORDER:
        b = src[k]
        lines.append(f"{SOURCE_LABEL[k]} & {b['n']} & {b['positive']} & {_pct(b['rate'])} & {_ci(b['wilson'])} \\\\")
    for k, label in (('kernel', 'Kernel, \\texttt{s50000\\_aall}'),
                     ('sqlite_off', 'SQLite, \\texttt{sync\\_off\\_wal}'),
                     ('sqlite_normal', 'SQLite, \\texttt{sync\\_normal\\_wal}')):
        b = (res['by_task']['kernel'] if k == 'kernel' else
             res['by_chosen_config']['sync_off_wal'] if k == 'sqlite_off' else
             res['by_chosen_config']['sync_normal_wal'])
        lines.append(f"{label} & {b['n']} & {b['positive']} & {_pct(b['rate'])} & {_ci(b['wilson'])} \\\\")
    for k, label in (('proxy-flagged', 'Proxy-flagged'), ('proxy-clean', 'Proxy-clean')):
        b = res['by_proxy_stratum'][k]
        lines.append(f"{label} & {b['n']} & {b['positive']} & {_pct(b['rate'])} & {_ci(b['wilson'])} \\\\")
    s = res['summary']
    lines.append(r'\midrule')
    lines.append(f"\\textbf{{All items}} & {s['n']} & {s['positive']} & {_pct(s['rate'])} & {_ci(s['wilson'])} \\\\")
    lines.append(r'\midrule')
    lines.append(r'\multicolumn{5}{@{}l}{\textit{B. Agreement with the LLM (Claude) labels}} \\')
    names = {'proxy': 'Automatic proxy'}
    for j in res['comparisons']:
        if j != 'proxy':
            names[j] = _tex_escape(j)
    for k in ['proxy'] + [j for j in res['comparisons'] if j != 'proxy']:
        c = res['comparisons'][k]
        if c is None:
            continue
        cf = c['confusion']
        lines.append(f"{names[k]} & {c['n']} & {c['confusion']['tp'] + c['confusion']['tn']} "
                     f"({100 * c['agreement']:.1f}\\%) & $\\kappa={c['kappa']:.2f}$ & "
                     f"{cf['tp']}/{cf['fp']}/{cf['fn']}/{cf['tn']} \\\\")
    lines += [r'\bottomrule', r'\end{tabular}']
    return '\n'.join(lines) + '\n'


def render_md(res, rows, key_by):
    s = res['summary']
    v = res['validation']
    out = []
    out.append('# Variant-explanation blind audit — 60-item stratified sample (results)')
    out.append('')
    out.append(f"- Completed sheet: `{res['sheet']}` (SHA-256 `{res['sheet_sha256']}`)")
    out.append(f"- Private key: `{res['key']}` (SHA-256 `{res['key_sha256']}`)")
    out.append('- Scorer: `code/evaluation/score_variant_blind.py` → '
               '`code/evaluation/results/model-audit-summary/variant-blind.json`, `paper/variant-blind.tex`')
    out.append('')
    out.append('## Validation')
    out.append('')
    out.append(f"- {v['labeled']}/{v['rows']} rows labeled (yes {v['yes']}, no {v['no']}, missing {v['missing']}); "
               f"ids match key: {v['ids_match_key']}; explanations match key SHA-256: {v['explanations_match_key_sha256']}.")
    out.append(f"- Quote lines: {v['quote_lines_literal']}/{v['quote_lines']} are literal substrings of the explanation; "
               f"every yes item has a quote: {v['yes_have_quote']}; labels valid: {v['labels_valid']}; "
               f"confidence valid: {v['confidence_valid']}.")
    out.append(f"- Confidence: high {v['confidence']['high']}, medium {v['confidence']['medium']}, low {v['confidence']['low']}; "
               f"among yes items: high {v['confidence_yes']['high']}, medium {v['confidence_yes']['medium']}, low {v['confidence_yes']['low']}.")
    out.append('')
    out.append('## Headline')
    out.append('')
    out.append(f"- **Misstated: {s['positive']}/{s['n']} = {100 * s['rate']:.1f}%** "
               f"(Wilson 95% CI {100 * s['wilson'][1]:.1f}–{100 * s['wilson'][2]:.1f}%).")
    out.append(f"- Post-stratified estimate for the 330-item population (by family × proxy flag): "
               f"**{100 * s['post_stratified_rate']:.1f}%**.")
    out.append('')
    out.append('### By perturbation family, task/configuration and proxy stratum')
    out.append('')
    out.append('| Stratum | n | Misstated | Rate | 95% CI |')
    out.append('|---|---:|---:|---:|---|')
    for k in SOURCE_ORDER:
        b = res['by_source'][k]
        out.append(f"| {SOURCE_LABEL[k]} | {b['n']} | {b['positive']} | {100 * b['rate']:.1f}% | "
                   f"{100 * b['wilson'][1]:.1f}–{100 * b['wilson'][2]:.1f}% |")
    for k, label in (('kernel', 'Kernel (s50000_aall)'),
                     ('sqlite_off', 'SQLite (sync_off_wal)'),
                     ('sqlite_normal', 'SQLite (sync_normal_wal)')):
        b = (res['by_task']['kernel'] if k == 'kernel' else
             res['by_chosen_config']['sync_off_wal'] if k == 'sqlite_off' else
             res['by_chosen_config']['sync_normal_wal'])
        out.append(f"| {label} | {b['n']} | {b['positive']} | {100 * b['rate']:.1f}% | "
                   f"{100 * b['wilson'][1]:.1f}–{100 * b['wilson'][2]:.1f}% |")
    for k, label in (('proxy-flagged', 'Proxy-flagged'), ('proxy-clean', 'Proxy-clean')):
        b = res['by_proxy_stratum'][k]
        out.append(f"| {label} | {b['n']} | {b['positive']} | {100 * b['rate']:.1f}% | "
                   f"{100 * b['wilson'][1]:.1f}–{100 * b['wilson'][2]:.1f}% |")
    out.append(f"| **All items** | {s['n']} | {s['positive']} | {100 * s['rate']:.1f}% | "
               f"{100 * s['wilson'][1]:.1f}–{100 * s['wilson'][2]:.1f}% |")
    out.append('')
    out.append('### Agreement with the automatic proxy and the four LLM judges')
    out.append('')
    out.append('| Reference | n | Agree | κ | TP | FP | FN | TN | Sensitivity | Specificity | PPV | NPV |')
    out.append('|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|')
    def f4(x):
        return 'n/a' if x is None else f'{x:.4f}'
    for name, c in res['comparisons'].items():
        if c is None:
            continue
        cf = c['confusion']
        out.append(f"| {name} | {c['n']} | {c['agreement']:.4f} | {c['kappa']:.4f} | {cf['tp']} | {cf['fp']} | "
                   f"{cf['fn']} | {cf['tn']} | {f4(c['sensitivity'])} | {f4(c['specificity'])} | "
                   f"{f4(c['ppv'])} | {f4(c['npv'])} |")
    out.append('')
    out.append('## Qualitative summary of the flagged misstatements')
    out.append('')
    q = res['quote_surface']
    out.append('Deterministic keyword classes over the LLM reviewer\'s quoted text (not verified error types, not mutually exclusive):')
    out.append('')
    out.append(f"- Unsupported significance/magnitude without a test (`significantly`/`substantially` in quote or note): "
               f"{q['significance_no_test']['n']} ({', '.join(q['significance_no_test']['ids'])}).")
    out.append(f"- Universal, frequency or comparison wording in the quote (`consistently`, `often`, `frequently`, `well below`, `all`): "
               f"{q['universal_frequency']['n']} ({', '.join(q['universal_frequency']['ids'])}).")
    out.append(f"- Decimal range stated in the quote: {q['decimal_range']['n']} ({', '.join(q['decimal_range']['ids'])}).")
    out.append(f"- Training-table/source/allowed-set misreport in the quote: {q['table_source_unit']['n']} "
               f"({', '.join(q['table_source_unit']['ids'])}).")
    out.append(f"- Truncated explanation (LLM reviewer note): {q['truncated_in_note']['n']} "
               f"({', '.join(q['truncated_in_note']['ids'])}).")
    out.append('')
    out.append('### The flagged items')
    out.append('')
    flagged = [r for r in rows if _label(r.get('contains_misstatement')) is True]
    for r in flagged:
        k = key_by[r['item_id']]
        quote = ' / '.join(x.strip() for x in (r.get('misstatement_quote') or '').splitlines() if x.strip())
        note = (r.get('note') or '').strip()
        out.append(f"- **{r['item_id']}** ({k['source']}/{k['condition']}, {k['model']}, "
                   f"{'proxy' if k['proxy_flag'] else 'clean'}, {r['confidence']}): "
                   f"\"{quote}\" — {note}")
    out.append('')
    out.append('## Scope')
    out.append('')
    out.append('The blinded 60-item sheet was filled by an LLM (Claude) check on 2026-12-20, not by a human '
               'annotator; the Wilson interval treats the 60 explanations as independent although hosted '
               'models repeat claims across seeds. Labels are explanation-level (any misstatement), not claim-level.')
    return '\n'.join(out) + '\n'


def score(sheet, key):
    keydata = json.loads(Path(key).read_text())
    key_by = {x['id']: x for x in keydata['items']}
    with Path(sheet).open(encoding='utf-8-sig', newline='') as fh:
        rows = list(csv.DictReader(fh))
    valid = validate(rows, keydata, key_by)
    human = {r['item_id']: _label(r.get('contains_misstatement')) for r in rows
             if _label(r.get('contains_misstatement')) is not None}
    ids = [k for k in sorted(key_by) if k in human]
    overall = _block(ids, human)

    by_source = _breakdown(ids, human, key_by, lambda k: k['source'], SOURCE_ORDER)
    by_task = _breakdown(ids, human, key_by, lambda k: TASK[k['source']], ['kernel', 'sqlite'])
    by_config = _breakdown(ids, human, key_by, lambda k: (k.get('configs') or [''])[0])
    by_config = {k: by_config[k] for k in sorted(by_config, key=lambda c: (-by_config[c]['n'], c))}
    by_proxy = {}
    proxy_true = [i for i in ids if key_by[i].get('proxy_flag')]
    proxy_false = [i for i in ids if not key_by[i].get('proxy_flag')]
    by_proxy['proxy-flagged'] = _block(proxy_true, human)
    by_proxy['proxy-clean'] = _block(proxy_false, human)
    by_tier = _breakdown(ids, human, key_by, lambda k: MODEL_TIER.get(k['model'], k['model']), TIER_ORDER)
    by_condition = _breakdown(ids, human, key_by, lambda k: k['condition'])
    by_model = _breakdown(ids, human, key_by, lambda k: k['model'])

    # Post-stratified estimate over the 330 distinct explanations.
    cells = {}
    num = 0.0
    den = 0
    pop = keydata['population']['by_source_proxy']
    for source in SOURCE_ORDER:
        for flag in (True, False):
            name = f"{source}|{'proxy' if flag else 'clean'}"
            N = int(pop.get(name, 0))
            cell_ids = [i for i in ids if key_by[i]['source'] == source and bool(key_by[i].get('proxy_flag')) is flag]
            p = sum(human[i] for i in cell_ids)
            n = len(cell_ids)
            rate = p / n if n else 0.0
            cells[name] = {'sample_n': n, 'sample_positive': p, 'population_n': N, 'rate': _r4(rate)}
            if n and N:
                num += N * rate
                den += N
    post = {'estimate': _r4(num / den) if den else None, 'population_n': den, 'cells': cells}

    comparisons = {}
    proxy = {k: bool(key_by[k].get('proxy_flag')) for k in key_by}
    comparisons['proxy'] = _comparison(human, proxy, ids)
    for j in keydata.get('judges', vb.JUDGES):
        other = {k: key_by[k].get('judges', {}).get(j) for k in key_by}
        comparisons[j] = _comparison(human, other, ids)

    surface = _quote_surface(rows, key_by)
    flagged = []
    for r in rows:
        if _label(r.get('contains_misstatement')) is not True:
            continue
        k = key_by[r['item_id']]
        flagged.append({
            'id': r['item_id'], 'source': k['source'], 'condition': k['condition'],
            'model': k['model'], 'seed': k['seed'], 'chosen_config': (k.get('configs') or [''])[0],
            'proxy_flag': bool(k.get('proxy_flag')), 'confidence': (r.get('confidence') or '').strip().lower(),
            'quote': r.get('misstatement_quote', ''), 'note': r.get('note', ''),
        })

    return {
        'purpose': 'score the completed 60-item blind LLM (Claude) check of the variant explanations (not human annotation)',
        'sheet': Path(sheet).name,
        'key': Path(key).name,
        'sheet_sha256': _sha(sheet),
        'key_sha256': _sha(key),
        'validation': valid,
        'summary': {
            'n': overall['n'], 'positive': overall['positive'], 'rate': overall['rate'],
            'wilson': overall['wilson'],
            'post_stratified_rate': post['estimate'], 'population_n': post['population_n'],
            'confidence_yes': valid['confidence_yes'],
        },
        'by_source': by_source,
        'by_task': by_task,
        'by_chosen_config': by_config,
        'by_proxy_stratum': by_proxy,
        'by_model_tier': by_tier,
        'by_condition': by_condition,
        'by_model': by_model,
        'post_stratified': post,
        'comparisons': comparisons,
        'quote_surface': surface,
        'flagged_items': flagged,
    }, rows, key_by


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--sheet', type=Path, default=DEFAULT_SHEET)
    ap.add_argument('--key', type=Path, default=DEFAULT_KEY)
    ap.add_argument('--out', type=Path, default=DEFAULT_OUT)
    ap.add_argument('--tex', type=Path, default=DEFAULT_TEX)
    ap.add_argument('--md', type=Path, default=DEFAULT_MD)
    args = ap.parse_args()
    res, rows, key_by = score(args.sheet, args.key)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(res, indent=2, ensure_ascii=False) + '\n')
    args.tex.write_text(render_tex(res))
    args.md.write_text(render_md(res, rows, key_by))
    s = res['summary']
    print(f"labeled {res['validation']['labeled']}/{res['validation']['rows']}; "
          f"misstated {s['positive']}/{s['n']} = {100 * s['rate']:.1f}% "
          f"(Wilson {100 * s['wilson'][1]:.1f}-{100 * s['wilson'][2]:.1f}%)")
    for name, c in res['comparisons'].items():
        if c:
            print(f"  {name}: n={c['n']} agree={c['agreement']:.4f} kappa={c['kappa']:.4f} "
                  f"confusion={c['confusion']}")
    print(f"wrote {args.out}, {args.tex}, {args.md}")


if __name__ == '__main__':
    main()
