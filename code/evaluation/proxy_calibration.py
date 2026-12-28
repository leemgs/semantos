#!/usr/bin/env python3
"""Calibrating the automatic overstatement proxy against the blind 60-item sample.

The v2 blind review (W3/Q5) points out that the comparative numbers for
mitigations, reasoning toggles and prompt/order/cap robustness are scored by an
automatic proxy whose validation against human labels is the 60-item blind
sample (recall 46.7%, specificity 86.7%, kappa 0.33), and asks how large the
bias is and whether the qualitative rankings survive a sensitivity correction.

This module uses only the committed records, summaries and blind sheets -- no
new model call, no new label, no human reading.  It reports:

1. Validation confusion of the automatic proxy on the blind 60
   (TP/FP/FN/TN, sensitivity, specificity, PPV, NPV with exact Clopper-Pearson
   95% intervals) and the same stratified by explanation source and by a
   deterministic keyword class of the misstatement quote (quantifier /
   significance / other).
2. For every proxy-scored condition (prompt robustness, mitigations, reasoning
   toggles, kernel instances): n, proxy-flagged k, observed rate with Wilson
   interval, and two sensitivity corrections assuming the blind-60 validation
   transfers:
     * Rogan-Gladen: pi = (p + Sp - 1) / (Se + Sp - 1), with percentile
       bootstrap 95% interval over both the 60 validation items and the n
       condition items (values outside [0,1] are flagged not identifiable);
     * predictive-value correction: pi = p*PPV + (1-p)*(1-NPV).
3. Paired exact McNemar tests of the proxy flag between each condition and the
   original within the same (model, seed) cells.
4. A check of every qualitative ranking the paper states on proxy numbers,
   under the observed proxy, the predictive-value correction and the
   Rogan-Gladen correction (with ties at the ceiling flagged).

Writes results/proxy-calibration/summary.json and paper/proxy-calibration.tex.
"""
import argparse
import collections
import json
import math
import statistics
from pathlib import Path

import numpy as np
from scipy.stats import beta as betadist

import prompt_robustness as pr
import mitigation_baseline as mb
import verifier_gate as vg

HERE = Path(__file__).resolve().parent
RES = HERE / 'results'
PAPER = HERE.parent.parent / 'paper'

B = 20000
SEED = 20261226
ARM_MODEL = {
    'DeepSeek-V3.2 +reasoning': 'DeepSeek-V3.2',
    'Nemotron-550B +reasoning': 'Nemotron-3-Ultra-550B',
    'Qwen3-235B thinking': 'Qwen3-235B',
    'Gemini-3.8-Flash minimal reasoning': 'Gemini-3.8-Flash',
}


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return [0.0, 0.0]
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [round(max(0.0, c - h), 4), round(min(1.0, c + h), 4)]


def cp_ci(k, n, alpha=0.05):
    """Exact Clopper-Pearson interval for k of n."""
    if n == 0:
        return [0.0, 1.0]
    lo = 0.0 if k == 0 else float(betadist.ppf(alpha / 2, k, n - k + 1))
    hi = 1.0 if k == n else float(betadist.ppf(1 - alpha / 2, k + 1, n - k))
    return [round(lo, 4), round(hi, 4)]


def mcnemar_exact(b, c):
    n = b + c
    if n == 0:
        return 1.0
    return round(float(min(1.0, 2 * sum(math.comb(n, k) for k in range(0, min(b, c) + 1)) / 2 ** n)), 6)


# ---------------------------------------------------------------------------
# 1. Validation on the blind 60
# ---------------------------------------------------------------------------
def validation(res, paper):
    items = vg.blind_items(Path(res), Path(paper))
    tp = sum(bool(i['human']) and bool(i['proxy_flag']) for i in items)
    fp = sum((not i['human']) and bool(i['proxy_flag']) for i in items)
    fn = sum(bool(i['human']) and not bool(i['proxy_flag']) for i in items)
    tn = sum((not i['human']) and not bool(i['proxy_flag']) for i in items)
    n = len(items)
    out = {
        'n': n, 'tp': tp, 'fp': fp, 'fn': fn, 'tn': tn,
        'sensitivity': round(tp / (tp + fn), 4), 'sensitivity_cp95': cp_ci(tp, tp + fn),
        'specificity': round(tn / (tn + fp), 4), 'specificity_cp95': cp_ci(tn, tn + fp),
        'ppv': round(tp / (tp + fp), 4), 'ppv_cp95': cp_ci(tp, tp + fp),
        'npv': round(tn / (tn + fn), 4), 'npv_cp95': cp_ci(tn, tn + fn),
        'proxy_flagged': tp + fp, 'human_positive': tp + fn,
        'proxy_flagged_positive_rate': round(tp / max(1, tp + fp), 4),
        'proxy_clean_positive_rate': round(fn / max(1, fn + tn), 4),
    }
    by_src = {}
    for src in sorted({i['source'] for i in items}):
        sub = [i for i in items if i['source'] == src]
        a = sum(bool(i['human']) and bool(i['proxy_flag']) for i in sub)
        b = sum((not i['human']) and bool(i['proxy_flag']) for i in sub)
        c = sum(bool(i['human']) and not bool(i['proxy_flag']) for i in sub)
        d = sum((not i['human']) and not bool(i['proxy_flag']) for i in sub)
        by_src[src] = {
            'n': len(sub), 'tp': a, 'fp': b, 'fn': c, 'tn': d,
            'sensitivity': round(a / (a + c), 4) if a + c else None,
            'sensitivity_cp95': cp_ci(a, a + c) if a + c else None,
            'specificity': round(d / (d + b), 4) if d + b else None,
            'specificity_cp95': cp_ci(d, d + b) if d + b else None,
        }
    # deterministic keyword class of the misstatement quote (approximate, not a label)
    key = json.loads((Path(paper) / 'annotation-variant-blind' / 'variant-blind-60-key.json').read_text())
    kv = {x['id']: x for x in key['items']}
    import csv
    import re
    rows = list(csv.DictReader((Path(paper) / 'annotation-variant-blind' / 'variant-blind-60-completed.csv')
                               .open(encoding='utf-8-sig')))
    by_id = {r['item_id']: r for r in rows}
    klass = collections.Counter()
    klass_pos = collections.Counter()
    for it in items:
        if not it['human']:
            continue
        r = by_id[it['id']]
        txt = (r.get('misstatement_quote', '') + ' ' + r.get('note', '')).lower()
        q = bool(re.search(r'consisten|always|all runs|across all|frequent|often|regularly|in all', txt))
        s = bool(re.search(r'significant|substantial|dramatic|markedly|considerabl', txt))
        k = 'both' if q and s else ('quantifier' if q else ('significance' if s else 'other'))
        klass[k] += 1
        if it['proxy_flag']:
            klass_pos[k] += 1
    out['by_quote_class_keyword'] = {
        k: {'n_positive': klass[k], 'proxy_flagged': klass_pos[k],
            'proxy_sensitivity': round(klass_pos[k] / klass[k], 4) if klass[k] else None}
        for k in ('quantifier', 'significance', 'both', 'other')
    }
    out['by_source'] = by_src
    return out


# ---------------------------------------------------------------------------
# 2. Condition table + corrections
# ---------------------------------------------------------------------------
def _cond_rows(res):
    res = Path(res)
    rows = []
    mit = json.loads((res / 'mitigation-baseline/summary.json').read_text())
    for c in ('original', 'verify', 'stats', 'verify+stats'):
        v = mit['conditions'][c]
        rows.append({'set': 'mitigation', 'condition': c, 'n': v['answers'], 'k': v['overstated_explanations']})
    pro = json.loads((res / 'prompt-robustness/summary.json').read_text())
    for c in ('original', 'paraphrase', 'reversed', 'shuffled', 'nocap', 'sampled'):
        v = pro['conditions'][c]
        rows.append({'set': 'prompt-robustness', 'condition': c, 'n': v['answers'], 'k': v['overstated_explanations']})
    rea = json.loads((res / 'reasoning-models/summary.json').read_text())
    for a in rea['arms']:
        for c in ('original', 'toggled'):
            v = a[c]
            rows.append({'set': 'reasoning', 'condition': f"{a['arm']} | {c}",
                         'n': v['answers'], 'k': v['overstated_explanations']})
    nd = json.loads((res / 'model-audit-summary/nondefault-subset.json').read_text())
    for inst in ('4ms', 'relabel', 'session'):
        v = nd['instances'][inst]
        rows.append({'set': 'kernel-instance', 'condition': inst, 'n': v['answers'], 'k': v['overstated']})
    return rows


def _corrections(row, val, boot):
    """Point estimates and bootstrap CIs for one condition row."""
    n, k = row['n'], row['k']
    p = k / n
    pi_pv = p * val['ppv'] + (1 - p) * (1 - val['npv'])
    denom = val['se'] + val['sp'] - 1.0
    pi_rg = (p + val['sp'] - 1.0) / denom if denom > 0 else None
    b_rg, b_pv = [], []
    for idx in boot['idx']:
        se, sp, ppv, npv, p_t = val['se_'][idx], val['sp_'][idx], val['ppv_'][idx], val['npv_'][idx], boot['p'][idx]
        b_pv.append(p_t * ppv + (1 - p_t) * (1 - npv))
        d = se + sp - 1.0
        if d > 0:
            b_rg.append((p_t + sp - 1.0) / d)
    def ci(arr):
        if not arr:
            return None
        return [round(float(np.percentile(arr, 2.5)), 4), round(float(np.percentile(arr, 97.5)), 4)]
    return {
        'n': n, 'k': k, 'p_obs': round(p, 4), 'p_obs_wilson95': wilson(k, n),
        'pi_rg': None if pi_rg is None else round(pi_rg, 4),
        'pi_rg_boot95': ci(b_rg),
        'pi_rg_identifiable': (pi_rg is not None and 0.0 <= pi_rg <= 1.0),
        'pi_pv': round(pi_pv, 4), 'pi_pv_boot95': ci(b_pv),
    }


def corrections(rows, val):
    rng = np.random.default_rng(SEED)
    # validation arrays: 30 positives (14 flagged), 30 negatives (4 flagged)
    vp = np.array([1] * val['tp'] + [0] * val['fn'])   # positives: proxy flag
    vn = np.array([1] * val['fp'] + [0] * val['tn'])   # negatives: proxy flag
    idx = np.arange(B)
    se = np.empty(B); sp = np.empty(B); ppv = np.empty(B); npv = np.empty(B)
    for i in idx:
        bp = rng.choice(vp, len(vp), replace=True)
        bn = rng.choice(vn, len(vn), replace=True)
        # resample also the size variation of the validation cells is ignored (fixed 30/30 design)
        se[i] = bp.mean() if bp.sum() > 0 else 1e-9
        sp[i] = 1.0 - bn.mean()
        f = int(bp.sum()); tn_i = int((1 - bn).sum())
        ppv[i] = f / (f + int(bn.sum())) if (f + int(bn.sum())) else 0.0
        npv[i] = tn_i / (tn_i + (len(bp) - f)) if (tn_i + (len(bp) - f)) else 0.0
    v = {
        'se_': se, 'sp_': sp, 'ppv_': ppv, 'npv_': npv,
        'se': float(vp.mean()), 'sp': float(1 - vn.mean()),
        'ppv': float(vp.mean() / (vp.mean() + vn.mean())),
        'npv': float((1 - vn.mean()) / ((1 - vn.mean()) + (1 - vp.mean()))),
    }
    out = []
    for row in rows:
        # target bootstrap: binomial resampling of k flags in n items
        p_t = rng.binomial(row['n'], row['k'] / row['n'], B) / row['n']
        boot = {'idx': idx, 'p': p_t}
        e = _corrections(row, v, boot)
        e.update({'set': row['set'], 'condition': row['condition']})
        e['mcnemar_vs_original'] = None
        out.append(e)
    return out, v


# ---------------------------------------------------------------------------
# 3. Paired proxy tests
# ---------------------------------------------------------------------------
def paired_tests(res):
    res = Path(res)
    out = {}
    # original: hosted models full-context answers from the main audit
    orig = {}
    for name, seed, ans, ev in mb.original_answers():
        orig[(name, seed)] = bool(pr.proxies(ans, ev)['overstated'])
    # mitigation
    mit_rec = [json.loads(x) for x in (res / 'mitigation-baseline/records.jsonl').read_text().splitlines() if x.strip()]
    latest = {}
    for r in mit_rec:
        latest[(r['model'], r['condition'], r['seed'])] = r
    for cond in ('verify', 'stats', 'verify+stats'):
        cells = [v for (m, c, s), v in latest.items() if c == cond and v.get('status') == 'valid']
        pairs = []
        for v in cells:
            key = (v['model'], v['seed'])
            if key in orig:
                ev = json.loads(v['prompt'])['evidence']
                pairs.append((orig[key], bool(pr.proxies(v['answer'], ev)['overstated'])))
        b = sum(o and not n for o, n in pairs)
        c = sum((not o) and n for o, n in pairs)
        out[f'mitigation: original vs {cond}'] = {
            'n_pairs': len(pairs), 'orig_flagged': sum(o for o, _ in pairs), 'cond_flagged': sum(n for _, n in pairs),
            'discordant_orig_only': b, 'discordant_cond_only': c, 'mcnemar_exact_two_sided_p': mcnemar_exact(b, c),
        }
    # prompt robustness
    pro_rec = [json.loads(x) for x in (res / 'prompt-robustness/records.jsonl').read_text().splitlines() if x.strip()]
    latest = {}
    for r in pro_rec:
        latest[(r['model'], r['condition'], r['seed'])] = r
    for cond in ('paraphrase', 'reversed', 'shuffled', 'nocap', 'sampled'):
        cells = [v for (m, c, s), v in latest.items() if c == cond and v.get('status') == 'valid']
        pairs = []
        for v in cells:
            key = (v['model'], v['seed'])
            if key in orig:
                ev = json.loads(v['prompt'])['evidence']
                pairs.append((orig[key], bool(pr.proxies(v['answer'], ev)['overstated'])))
        b = sum(o and not n for o, n in pairs)
        c = sum((not o) and n for o, n in pairs)
        out[f'prompt-robustness: original vs {cond}'] = {
            'n_pairs': len(pairs), 'orig_flagged': sum(o for o, _ in pairs), 'cond_flagged': sum(n for _, n in pairs),
            'discordant_orig_only': b, 'discordant_cond_only': c, 'mcnemar_exact_two_sided_p': mcnemar_exact(b, c),
        }
    # reasoning toggles
    rea_rec = [json.loads(x) for x in (res / 'reasoning-models/records.jsonl').read_text().splitlines() if x.strip()]
    for arm, model in ARM_MODEL.items():
        pairs = []
        for r in rea_rec:
            if r['arm'] != arm or r.get('status') != 'valid':
                continue
            key = (model, r['seed'])
            if key in orig:
                ev = json.loads(r['prompt'])['evidence']
                pairs.append((orig[key], bool(pr.proxies(r['answer'], ev)['overstated'])))
        b = sum(o and not n for o, n in pairs)
        c = sum((not o) and n for o, n in pairs)
        out[f'reasoning: original vs {arm}'] = {
            'n_pairs': len(pairs), 'orig_flagged': sum(o for o, _ in pairs), 'cond_flagged': sum(n for _, n in pairs),
            'discordant_orig_only': b, 'discordant_cond_only': c, 'mcnemar_exact_two_sided_p': mcnemar_exact(b, c),
        }
    return out


# ---------------------------------------------------------------------------
# 4. Qualitative ranking checks
# ---------------------------------------------------------------------------
def _get(corr, set_name, cond):
    for e in corr:
        if e['set'] == set_name and e['condition'] == cond:
            return e
    raise KeyError((set_name, cond))


def _clip(x):
    return max(0.0, min(1.0, x))


def ranking_checks(corr):
    checks = [
        ('mitigation', 'verify', 'original', '<', 'verify instruction reduces flagged quantifiers (21 to 1)'),
        ('mitigation', 'stats', 'original', '<', 'summary statistics reduce flagged quantifiers (21 to 4)'),
        ('mitigation', 'verify+stats', 'original', '<', 'both reduce flagged quantifiers (21 to 0)'),
        ('mitigation', 'verify', 'stats', '<', 'verify (1) lower than stats (4)'),
        ('mitigation', 'verify+stats', 'stats', '<', 'both (0) lower than stats (4)'),
        ('prompt-robustness', 'paraphrase', 'original', '<', 'paraphrased prompt lower (15 vs 21)'),
        ('prompt-robustness', 'reversed', 'original', '<', 'reversed runs lower (13 vs 21)'),
        ('prompt-robustness', 'shuffled', 'original', '<', 'shuffled runs lower (9 vs 21)'),
        ('prompt-robustness', 'sampled', 'original', '<', 'sampling lower (13 vs 21)'),
        ('prompt-robustness', 'nocap', 'original', '=', 'no citation cap equal (21 vs 21)'),
        ('prompt-robustness', 'shuffled', 'paraphrase', '<', 'shuffled lower than paraphrase (9 vs 15)'),
        ('reasoning', 'Nemotron-550B +reasoning | toggled', 'Nemotron-550B +reasoning | original', '<',
         'Nemotron with reasoning flags fewer (5 to 2)'),
        ('reasoning', 'Gemini-3.8-Flash minimal reasoning | toggled', 'Gemini-3.8-Flash minimal reasoning | original', '<',
         'Gemini-Flash minimal reasoning flags fewer (2 to 1)'),
        ('reasoning', 'DeepSeek-V3.2 +reasoning | toggled', 'DeepSeek-V3.2 +reasoning | original', '=',
         'DeepSeek with reasoning unchanged (4 to 4)'),
        ('reasoning', 'Qwen3-235B thinking | toggled', 'Qwen3-235B thinking | original', '=',
         'Qwen3 thinking unchanged (5 to 5)'),
    ]
    out = []
    for set_name, a, b, direction, note in checks:
        ea, eb = _get(corr, set_name, a), _get(corr, set_name, b)
        def holds(x, y):
            return x < y if direction == '<' else (x == y)
        rec = {
            'set': set_name, 'a': a, 'b': b, 'direction': direction, 'note': note,
            'observed': {'a': ea['k'], 'b': eb['k'], 'n': [ea['n'], eb['n']], 'holds': holds(ea['p_obs'], eb['p_obs'])},
            'pv_corrected': {'a': ea['pi_pv'], 'b': eb['pi_pv'], 'holds': holds(ea['pi_pv'], eb['pi_pv'])},
        }
        rg_a = ea['pi_rg']; rg_b = eb['pi_rg']
        if rg_a is None or rg_b is None:
            rec['rg_corrected'] = {'a': rg_a, 'b': rg_b, 'holds': None, 'status': 'unidentifiable'}
        else:
            ca, cb = _clip(rg_a), _clip(rg_b)
            tie = (ca == cb)
            rec['rg_corrected'] = {'a': rg_a, 'b': rg_b, 'clipped': [round(ca, 4), round(cb, 4)],
                                   'holds': holds(ca, cb),
                                   'status': ('preserved' if holds(ca, cb) else
                                              ('tie_at_boundary' if ca == cb else 'reversed'))}
        out.append(rec)
    return out


def evaluate(res=RES, paper=PAPER):
    val = validation(res, paper)
    rows = _cond_rows(res)
    corr, _ = corrections(rows, val)
    tests = paired_tests(res)
    ranks = ranking_checks(corr)
    summary = {
        'scope': 'committed records, summaries and blind sheets only; no new call, label or human reading',
        'bootstrap': {'B': B, 'seed': SEED},
        'validation_blind60': val,
        'conditions': corr,
        'paired_proxy_tests': tests,
        'ranking_checks': ranks,
        'ranking_summary': {
            'n': len(ranks),
            'observed_holds': sum(r['observed']['holds'] for r in ranks),
            'pv_holds': sum(r['pv_corrected']['holds'] for r in ranks),
            'rg_status': dict(collections.Counter(r['rg_corrected'].get('status', 'unidentifiable') if r['rg_corrected']['holds'] is None
                                                  else r['rg_corrected']['status'] for r in ranks)),
            'rg_holds': sum(bool(r['rg_corrected']['holds']) for r in ranks),
        },
    }
    return summary


def _f(x, nd=1):
    return '--' if x is None else f'{100 * x:.{nd}f}'


def _ci(ci):
    return '--' if ci is None else f"[{100 * ci[0]:.0f},{100 * ci[1]:.0f}]"


def write_tex(out, path):
    val = out['validation_blind60']
    L = []
    L.append('\\begin{adjustbox}{max width=\\textwidth}')
    L.append('{\\scriptsize\\setlength{\\tabcolsep}{2pt}')
    L.append('\\begin{tabular}{@{}lrrrr@{}}')
    L.append('\\toprule')
    L.append('Stratum (blind 60) & $n$ & Sens. & Spec. & TP/FP/FN/TN \\\\')
    L.append('\\midrule')
    L.append(f"All & {val['n']} & {100 * val['sensitivity']:.1f} [{100 * val['sensitivity_cp95'][0]:.0f},{100 * val['sensitivity_cp95'][1]:.0f}] & "
             f"{100 * val['specificity']:.1f} [{100 * val['specificity_cp95'][0]:.0f},{100 * val['specificity_cp95'][1]:.0f}] & "
             f"{val['tp']}/{val['fp']}/{val['fn']}/{val['tn']} \\\\")
    for src, s in val['by_source'].items():
        if s['sensitivity'] is None or s['specificity'] is None:
            continue
        L.append(f"{src} & {s['n']} & {100 * s['sensitivity']:.0f} & {100 * s['specificity']:.0f} & "
                 f"{s['tp']}/{s['fp']}/{s['fn']}/{s['tn']} \\\\")
    L.append('\\bottomrule')
    L.append('\\end{tabular}')
    L.append('}')
    L.append('\\end{adjustbox}')
    L.append('\\par\\vspace{3pt}')
    L.append('\\begin{adjustbox}{max width=\\textwidth}')
    L.append('{\\scriptsize\\setlength{\\tabcolsep}{2pt}')
    L.append('\\begin{tabular}{@{}lrrrrrr@{}}')
    L.append('\\toprule')
    L.append('Condition (proxy-scored) & $k/n$ & Proxy\\% & PV-corr.\\% & PV 95\\% & RG-corr.\\% & RG 95\\% \\\\')
    L.append('\\midrule')
    for e in out['conditions']:
        rg = '--' if e['pi_rg'] is None else (f"{100 * e['pi_rg']:.0f}" if e['pi_rg_identifiable'] else f">{100 * _clip(e['pi_rg']):.0f}*")
        rg_ci = '--' if e['pi_rg_boot95'] is None else _ci([_clip(e['pi_rg_boot95'][0]), _clip(e['pi_rg_boot95'][1])])
        L.append(f"{e['set']}: {e['condition']} & {e['k']}/{e['n']} & {100 * e['p_obs']:.1f} & "
                 f"{100 * e['pi_pv']:.0f} & {_ci(e['pi_pv_boot95'])} & {rg} & {rg_ci} \\\\")
    L.append('\\bottomrule')
    L.append('\\end{tabular}')
    L.append('}')
    L.append('\\end{adjustbox}')
    Path(path).write_text('\n'.join(L) + '\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=str(RES / 'proxy-calibration'))
    ap.add_argument('--tex', default=str(PAPER / 'proxy-calibration.tex'))
    args = ap.parse_args()
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    res = evaluate()
    (out_dir / 'summary.json').write_text(json.dumps(res, indent=1) + '\n')
    write_tex(res, args.tex)
    v = res['validation_blind60']
    print('validation', v['tp'], v['fp'], v['fn'], v['tn'], 'sens', v['sensitivity'], 'spec', v['specificity'],
          'ppv', v['ppv'], 'npv', v['npv'])
    for e in res['conditions']:
        print(f"{e['set']}:{e['condition']}: {e['k']}/{e['n']} p={e['p_obs']:.2f} pv={e['pi_pv']:.2f} "
              f"rg={e['pi_rg']} id={e['pi_rg_identifiable']}")
    print('ranking summary:', res['ranking_summary'])
    for r in res['ranking_checks']:
        print(' ', r['note'], 'obs', r['observed']['holds'], 'pv', r['pv_corrected']['holds'],
              'rg', r['rg_corrected'].get('status'), r['rg_corrected']['holds'])
    print('paired tests:', {k: (v['discordant_orig_only'], v['discordant_cond_only'], v['mcnemar_exact_two_sided_p'])
                            for k, v in res['paired_proxy_tests'].items()})


if __name__ == '__main__':
    main()
