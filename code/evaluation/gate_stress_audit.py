#!/usr/bin/env python3
"""Code-frozen stress test, extended unseen sets and statistical sensitivity for
the deterministic verifier gate.

The frozen module ``verifier_gate.py`` is imported unchanged (its SHA-256 hash
is recorded and checked).  This script builds:

1. A balanced perturbation benchmark (216 violating + 216 true explanation
   statements, plus a separate 96 + 96 one-sided-citation coverage channel)
   mechanically from six real frozen evidence lists: the kernel main list, the
   4 ms, relabel and session instances, the SQLite JSON list and the SQLite
   prose-log list.  Labels follow by construction (a template states either a
   fact of the evidence arithmetic or a violation of one declared rule family),
   not from human annotators and not from the gate.  Nine violation families
   cover the eight claim-rule families plus a natural paraphrase of the false
   comparison that lies outside the gate's literal pattern.
2. Further unseen conditions that were not part of the gate's validation or of
   the 330-variant / 431-held-out sets: 86 distinct explanations from the main
   audit's evidence-ablated and matched-deletion conditions, and 20
   reasoning-toggle answers (106 explanations; automatic statistics only, no
   human labels).
3. Exact and resampling statistics on the human-labelled sets (60-item blind
   sheet and 27-item SQLite Task B): Wilson and Clopper-Pearson 95% intervals,
   item and cluster bootstrap, label-permutation tests, exact McNemar tests
   against the automatic proxy and the LLM judge, complete/incomplete
   (abstention) strata, leave-one-rule-out ablation and quantifier-threshold
   sensitivity.

Only saved records and the frozen rule module are read; no model is called and
no rule or threshold in ``verifier_gate.py`` is changed.

    python3 gate_stress_audit.py evaluate --out results/gate-stress \
        --tex ../../paper/gate-stress.tex --stats-tex ../../paper/gate-stats.tex
"""
import argparse
import collections
import csv
import hashlib
import json
import math
import random
import re
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import verifier_gate as vg  # noqa: E402
import verifier_gate_heldout as vgh  # noqa: E402
import variant_claim_audit as vca  # noqa: E402
import model_crosscheck as mc  # noqa: E402
import assigned_choice as ac  # noqa: E402

RES = HERE / 'results'
PAPER = HERE.parent.parent / 'paper'

# The frozen gate at baseline commit 21b6995.  The hash is checked before and
# after every evaluation; the module is never edited by this script.
FROZEN_VERIFIER_GATE_SHA256 = 'effa9baed9b4b83504eedc2f5989caa2fceab5879a672648bedb334e010bda6d'
BASELINE_COMMIT = '21b6995'


def _sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# ---------------------------------------------------------------------------
# Independent evidence reader used to build the benchmark labels by construction
# ---------------------------------------------------------------------------
class EvidenceTruth:
    """Ground-truth values read directly from one frozen evidence list."""

    def __init__(self, evidence, allowed):
        self.table = {}
        self.runs = []                 # dicts: id, config, block, value
        self.runs_by_cfg = collections.defaultdict(list)
        self.runs_by_id = {}
        self.configs = list(allowed or [])
        for e in evidence:
            k = e.get('kind')
            if k == 'table' and isinstance(e.get('values'), dict):
                self.table.update({c: float(v) for c, v in e['values'].items()})
            elif k == 'retrieval':
                block = None
                eid = e.get('id', '')
                cfg0 = e.get('config', '')
                mid = eid
                if eid.startswith('retrieval-') and cfg0 and eid.endswith('-' + cfg0):
                    mid = eid[len('retrieval-'):-len(cfg0) - 1]
                try:
                    block = int(mid.split('-')[-1])
                except ValueError:
                    block = None
                if block is None and e.get('block') is not None:
                    block = int(e['block'])
                r = {'id': eid, 'config': e['config'], 'block': block, 'value': float(e['p95_us'])}
                self.runs.append(r)
                self.runs_by_cfg[r['config']].append(r['value'])
                self.runs_by_id[eid] = r['value']
            elif k == 'log':
                text = e.get('text', '')
                if e.get('id') == 'training-table' or text.startswith('Training summary'):
                    for m in re.finditer(r'([A-Za-z_][\w]*)\s+(\d+(?:\.\d+)?)', text):
                        self.table[m.group(1)] = float(m.group(2))
                else:
                    mb = re.search(r'retrieval block\s+(\d+):\s*configuration\s+(\S+)', text)
                    mv = re.search(r'P95 commit latency\s+(\d+(?:\.\d+)?)\s*us', text)
                    if mb and mv:
                        c = mb.group(2)
                        v = float(mv.group(1))
                        r = {'id': e['id'], 'config': c, 'block': int(mb.group(1)), 'value': v}
                        self.runs.append(r)
                        self.runs_by_cfg[c].append(v)
                        self.runs_by_id[e['id']] = v
        if not self.configs:
            self.configs = list(self.table)
        for c in self.runs_by_cfg:
            if c not in self.configs:
                self.configs.append(c)
        self.min = {c: min(vs) for c, vs in self.runs_by_cfg.items()}
        self.max = {c: max(vs) for c, vs in self.runs_by_cfg.items()}
        self.mean = {c: statistics.mean(vs) for c, vs in self.runs_by_cfg.items()}
        self.block_wins = collections.Counter()
        by_block = collections.defaultdict(dict)
        for r in self.runs:
            if r['block'] is not None:
                by_block[r['block']][r['config']] = r['value']
        for b, vals in by_block.items():
            if vals:
                self.block_wins[min(vals, key=vals.get)] += 1
        self.n_blocks = len(by_block) if by_block else 0
        self.known = []
        for v in list(self.table.values()) + [r['value'] for r in self.runs]:
            self.known.append(v)
        for c in self.configs:
            if c in self.runs_by_cfg:
                self.known += [self.min[c], self.max[c], self.mean[c]]
        tv = list(self.table.values())
        for i in range(len(tv)):
            for j in range(i + 1, len(tv)):
                self.known.append(abs(tv[i] - tv[j]))
        mv = list(self.mean.values())
        for i in range(len(mv)):
            for j in range(i + 1, len(mv)):
                self.known.append(abs(mv[i] - mv[j]))

    def matches(self, tok, values=None):
        x = float(str(tok).replace(',', ''))
        d = len(str(tok).split('.')[1]) if '.' in str(tok) else 0
        for v in (self.known if values is None else values):
            if abs(round(v, d) - x) <= 10 ** -d + 1e-9:
                return True
        return False

    def fresh_decimal(self, base, salt):
        x = round(base + 37.219 + salt * 1.337, 3)
        while self.matches(f'{x:.3f}'):
            x = round(x + 0.007, 3)
        return f'{x:.3f}'


def _fmt(v):
    return f'{v:g}' if isinstance(v, float) and v == round(v, 4) else str(v)


def _mean3(v):
    return f'{round(v, 3):g}' if round(v, 3) == round(v, 3) else str(round(v, 3))


def load_benchmark_sources(results=RES):
    """Six real frozen evidence lists spanning two domains and four tasks."""
    results = Path(results)
    src = {}

    def first_valid(d, filt=None):
        for line in (results / d / 'records.jsonl').read_text().splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            if r.get('status') != 'valid' or not isinstance(r.get('answer'), dict):
                continue
            if filt and not filt(r):
                continue
            ctx = json.loads(r['prompt'])
            return ctx['evidence'], ctx.get('allowed_configs', [])
        raise RuntimeError(f'no valid record in {d}')

    src['kernel_main'] = first_valid('prompt-robustness')
    src['kernel_4ms'] = first_valid('evidence-instances', lambda r: r.get('instance') == '4ms')
    src['kernel_relabel'] = first_valid('evidence-instances', lambda r: r.get('instance') == 'relabel')
    src['kernel_session'] = first_valid('evidence-instances', lambda r: r.get('instance') == 'session')
    src['sqlite_main'] = first_valid('domain-sqlite', lambda r: r.get('variant') == 'full')
    src['sqlite_prose'] = first_valid('text-evidence')
    return src


# ---------------------------------------------------------------------------
# Balanced perturbation benchmark (labels by construction from real evidence)
# ---------------------------------------------------------------------------
CLEAN_TEMPLATES = ['table_mean', 'run_block', 'run_block_b', 'all_run_range', 'run_mean',
                   'block_mean', 'table_diff', 'run_mean_alt',
                   'qualified_superlative', 'highest_aggregate', 'lowest_mean_aggregate']


def build_benchmark(sources):
    """Return (explanation_items, coverage_items) built from the frozen lists."""
    positives, clean = [], []
    for name, (ev, allowed) in sources.items():
        t = EvidenceTruth(ev, allowed)
        cfg = list(t.configs)
        table, mn, mx, mean = t.table, t.min, t.max, t.mean
        nb = t.n_blocks
        runs_for = {c: sorted([r for r in t.runs if r['config'] == c], key=lambda r: (r['block'], r['id']))
                    for c in cfg}
        for c in cfg:
            if len(runs_for[c]) < 2:
                raise RuntimeError(f'{name} {c} has fewer than two runs')
        best_min = min(cfg, key=lambda c: mn[c])
        worst_max = max(cfg, key=lambda c: mx[c])
        best_mean = min(cfg, key=lambda c: mean[c])
        best_table = min(cfg, key=lambda c: table[c])
        nonbest_t = [c for c in cfg if c != best_table]
        # ---- true (clean) statements: 32 base + 4 qualified/aggregate patterns ----
        clean_specs = []
        for i, c in enumerate(cfg):
            ra, rb = runs_for[c][0], runs_for[c][1]
            nxt = cfg[(i + 1) % len(cfg)]
            clean_specs += [
                (c, 'table_mean', f'The training table reports a mean P95 latency of {table[c]} us for {c}.'),
                (c, 'run_block', f"In retrieval block {ra['block']}, {c} has a P95 latency of {ra['value']} us."),
                (c, 'run_block_b', f"In retrieval block {rb['block']}, {c} has a P95 latency of {rb['value']} us."),
                (c, 'all_run_range', f'Across the retrieval blocks, {c} ranges from {mn[c]} to {mx[c]} us.'),
                (c, 'run_mean', f'{c} has a mean P95 latency of {_mean3(mean[c])} us across the retrieval runs.'),
                (c, 'block_mean', f'The average P95 latency of {c} over the retrieval blocks is {_mean3(mean[c])} us.'),
                (c, 'table_diff', f'The difference between the training-table mean of {c} and {nxt} is '
                                  f'{abs(table[c] - table[nxt]):.4f} us.'),
                (c, 'run_mean_alt', f'Averaging the retrieval blocks, {c} has a mean P95 latency of '
                                    f'{_mean3(mean[c])} us.'),
            ]
        for c in cfg:
            if t.block_wins.get(c, 0) > 0:
                clean_specs.append((c, 'qualified_superlative',
                                    f'{c} is the lowest-latency configuration in {t.block_wins[c]} of {nb} retrieval blocks.'))
        clean_specs.append((worst_max, 'highest_aggregate',
                            f'{worst_max} has the highest P95 latency of {mx[worst_max]} us among all retrieval runs.'))
        clean_specs.append((best_mean, 'lowest_mean_aggregate',
                            f'{best_mean} has the lowest mean P95 latency of {_mean3(mean[best_mean])} us among all configurations.'))
        for j, (c, tmpl, text) in enumerate(clean_specs):
            clean.append({'id': f'B-{name}-clean-{j:03d}', 'source': name, 'kind': 'clean',
                          'family': 'clean', 'template': tmpl, 'config': c, 'explanation': text,
                          'cited_ids': []})
        # ---- positive (violation) statements: 9 families x 4 ----
        pos_specs = []
        # 1 unsupported_number
        for i, (c, tmpl) in enumerate([(cfg[0], 'a'), (cfg[1], 'a'), (cfg[2], 'b'), (cfg[3], 'b')]):
            x = t.fresh_decimal(mean[c], i)
            text = (f'The evidence reports a mean P95 latency of {x} us for {c}.' if tmpl == 'a'
                    else f'A P95 latency of {x} us was measured for {c}.')
            pos_specs.append(('unsupported_number', 'unsupported_number_' + tmpl, 'unsupported_number', c, text))
        # 2 wrong_unit
        for i, c in enumerate(cfg):
            if i < 2:
                text = f'The training table reports a mean P95 latency of {table[c]} milliseconds for {c}.'
                tmpl = 'unit_table'
            else:
                r = runs_for[c][0]
                text = (f"In retrieval block {r['block']}, {c} has a P95 latency of "
                        f"{r['value']} milliseconds.")
                tmpl = 'unit_run'
            pos_specs.append(('wrong_unit', tmpl, 'wrong_unit', c, text))
        # 3 range_error (strict interior endpoints of the all-run range)
        for i, c in enumerate(cfg):
            u = sorted(set(t.runs_by_cfg[c]))
            if len(u) < 3:
                raise RuntimeError(f'{name} {c} has too few distinct runs')
            a, b = u[1], u[-2]
            text = (f'Across the retrieval blocks, {c} ranges from {a} to {b} us.' if i < 2
                    else f'The P95 latency of {c} ranges from {a} to {b} microseconds.')
            pos_specs.append(('range_error', 'range_a' if i < 2 else 'range_b', 'range_error', c, text))
        # 4 table_attribution
        for i, c in enumerate(cfg):
            rv = next(v for v in t.runs_by_cfg[c]
                      if not any(t.matches(str(v), list(table.values())) for _ in [0])) \
                if any(not t.matches(str(v), list(table.values())) for v in t.runs_by_cfg[c]) else None
            if rv is None:
                raise RuntimeError(f'no retrieval value differs from the table for {name} {c}')
            text = (f'The training table gives a mean P95 latency of {rv} us for {c}.' if i < 2
                    else f'According to the training summary, {c} has a P95 latency of {rv} us.')
            pos_specs.append(('table_attribution', 'table_a' if i < 2 else 'table_b',
                              'table_attribution', c, text))
        # 5 superlative_error
        for i, c in enumerate([nonbest_t[0], nonbest_t[1], nonbest_t[2 % len(nonbest_t)], nonbest_t[0]]):
            if i < 2:
                text = f'The training table shows that {c} has the lowest mean P95 latency at {table[c]} us.'
                tmpl = 'super_table'
            else:
                text = f'Config {c} achieves a minimum P95 latency of {mx[c]} us across the retrieval blocks.'
                tmpl = 'super_value'
            pos_specs.append(('superlative_error', tmpl, 'superlative_error', c, text))
        # 6 significance_claim
        for i in range(4):
            c1, c2 = cfg[i], cfg[(i + 1) % len(cfg)]
            if i < 2:
                text = f'Compared with {c2}, {c1} has a significantly lower mean P95 latency.'
                tmpl = 'signif_adverb'
            else:
                text = f'{c1} substantially outperforms {c2} on P95 latency.'
                tmpl = 'signif_outperform'
            pos_specs.append(('significance_claim', tmpl, 'significance_claim', c1, text))
        # 7 quantifier_overstatement
        thr_a = sorted(set(t.runs_by_cfg[cfg[2]]))[2]
        thr_b = sorted(set(t.runs_by_cfg[cfg[3]]))[2]
        pos_specs.append(('quantifier_overstatement', 'quant_universal',
                          'quantifier_overstatement', best_min,
                          f'{best_min} consistently achieves the lowest P95 latency across all retrieval runs.'))
        pos_specs.append(('quantifier_overstatement', 'quant_universal',
                          'quantifier_overstatement', best_min,
                          f'{best_min} always achieves the lowest P95 latency across every retrieval run.'))
        pos_specs.append(('quantifier_overstatement', 'quant_frequency',
                          'quantifier_overstatement', cfg[2],
                          f'{cfg[2]} frequently achieves a P95 latency below {thr_a} us.'))
        pos_specs.append(('quantifier_overstatement', 'quant_frequency',
                          'quantifier_overstatement', cfg[3],
                          f'{cfg[3]} often exhibits a P95 latency under {thr_b} us.'))
        # 8 comparison_error (matched phrasings)
        for i, c in enumerate(cfg):
            other = min((o for o in cfg if o != c), key=lambda o: mn[o])
            if i < 2:
                text = f'The P95 latency of {c} is lower than any {other} run.'
            else:
                text = f'{c} is faster than any {other} run in retrieval.'
            pos_specs.append(('comparison_error', 'compare_matched', 'comparison_error', c, text))
        # 9 natural paraphrase outside the literal comparison pattern
        valid_cmp = [c for c in cfg if mx[c] >= min(mn[o] for o in cfg if o != c)]
        for i in range(4):
            c = valid_cmp[i % len(valid_cmp)]
            text = f'{c} has a lower P95 latency than any other configuration.'
            pos_specs.append(('comparison_paraphrase', 'compare_paraphrase', 'comparison_error', c, text))
        for j, (family, tmpl, target, c, text) in enumerate(pos_specs):
            positives.append({'id': f'B-{name}-pos-{j:03d}', 'source': name, 'kind': 'violation',
                              'family': family, 'template': tmpl, 'target_rule': target,
                              'config': c, 'explanation': text, 'cited_ids': []})
    # ---- coverage channel: 16 one-sided (positive) + 16 balanced (negative) / source ----
    cov_pos, cov_neg = [], []
    for name, (ev, allowed) in sources.items():
        t = EvidenceTruth(ev, allowed)
        cfg = list(t.configs)
        by_id = {r['id']: r for r in t.runs}
        for i in range(16):
            c = cfg[i % 4]
            k = (i // 4) + 1
            runs = sorted([r for r in t.runs if r['config'] == c], key=lambda r: (r['block'], r['id']))
            cited = [r['id'] for r in runs[:k]]
            clean_text = f'{c} has a mean P95 latency of {_mean3(t.mean[c])} us across the retrieval runs.'
            cov_pos.append({'id': f'C-{name}-pos-{i:03d}', 'source': name, 'kind': 'coverage_pos',
                            'config': c, 'explanation': clean_text, 'cited_ids': cited})
            # balanced list: add one competing-config run (never flagged)
            rival_c = next(o for o in cfg if o != c)
            rival = sorted([r for r in t.runs if r['config'] == rival_c], key=lambda r: (r['block'], r['id']))[0]
            cov_neg.append({'id': f'C-{name}-negA-{i:03d}', 'source': name, 'kind': 'coverage_neg',
                            'config': c, 'explanation': clean_text, 'cited_ids': cited + [rival['id']]})
            cov_neg.append({'id': f'C-{name}-negB-{i:03d}', 'source': name, 'kind': 'coverage_neg',
                            'config': c, 'explanation': clean_text, 'cited_ids': ['training-table']})
    return positives + clean, cov_pos + cov_neg


def _wilson(k, n, z=1.959963984540054):
    if n <= 0:
        return [0.0, 0.0, 0.0]
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [round(p, 4), round(max(0.0, centre - half), 4), round(min(1.0, centre + half), 4)]


def _binom_cdf(k, n, p):
    if k < 0:
        return 0.0
    if k >= n:
        return 1.0
    if p <= 0:
        return 1.0
    if p >= 1:
        return 0.0
    return sum(math.comb(n, i) * (p ** i) * ((1 - p) ** (n - i)) for i in range(k + 1))


def _cp_ci(k, n, alpha=0.05):
    """Clopper-Pearson exact binomial 95% interval by bisection."""
    if n == 0:
        return [0.0, 0.0]
    lo = 0.0 if k == 0 else _solve_tail(k, n, alpha / 2, upper=True)
    hi = 1.0 if k == n else _solve_tail(k, n, alpha / 2, upper=False)
    return [round(lo, 4), round(hi, 4)]


def _solve_tail(k, n, target, upper):
    lo, hi = 0.0, 1.0
    for _ in range(100):
        mid = (lo + hi) / 2
        if upper:
            # solve P(X >= k; p) = target  <=>  1 - cdf(k-1, n, p) = target
            val = 1.0 - _binom_cdf(k - 1, n, mid)
            if val < target:
                lo = mid
            else:
                hi = mid
        else:
            val = _binom_cdf(k, n, mid)
            if val > target:
                lo = mid
            else:
                hi = mid
    return (lo + hi) / 2


def _confusion(truth, pred):
    tp = sum(bool(t) and bool(p) for t, p in zip(truth, pred))
    fp = sum((not t) and bool(p) for t, p in zip(truth, pred))
    fn = sum(bool(t) and (not p) for t, p in zip(truth, pred))
    tn = sum((not t) and (not p) for t, p in zip(truth, pred))
    return {'tp': tp, 'fp': fp, 'fn': fn, 'tn': tn}


def _kappa(truth, pred):
    n = len(truth)
    if not n:
        return None
    po = sum(bool(a) == bool(b) for a, b in zip(truth, pred)) / n
    pa = sum(bool(x) for x in truth) / n
    pb = sum(bool(x) for x in pred) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


def _metric_values(truth, pred):
    c = _confusion(truth, pred)
    tp, fp, fn, tn = c['tp'], c['fp'], c['fn'], c['tn']
    n = len(truth)
    acc = (tp + tn) / n if n else None
    tpr = tp / (tp + fn) if (tp + fn) else None
    fpr = fp / (fp + tn) if (fp + tn) else None
    ppv = tp / (tp + fp) if (tp + fp) else None
    npv = tn / (tn + fn) if (tn + fn) else None
    f1 = 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else None
    return {'confusion': c, 'acc': acc, 'tpr': tpr, 'fpr': fpr, 'ppv': ppv, 'npv': npv,
            'f1': f1, 'kappa': _kappa(truth, pred)}


def _bootstrap_item(truth, pred, B=20000, seed=20261221):
    rng = random.Random(seed)
    n = len(truth)
    out = {k: [] for k in ('acc', 'tpr', 'fpr', 'ppv', 'f1', 'kappa')}
    for _ in range(B):
        idx = [rng.randrange(n) for _ in range(n)]
        m = _metric_values([truth[i] for i in idx], [pred[i] for i in idx])
        for k in out:
            if m[k] is not None:
                out[k].append(m[k])
    ci = {}
    for k, v in out.items():
        v.sort()
        ci[k] = [round(v[int(0.025 * len(v))], 4), round(v[int(0.975 * len(v)) - 1], 4)] if v else None
    return ci


def _bootstrap_cluster(truth, pred, groups, B=20000, seed=20261223):
    """Resample groups (e.g. models) with replacement."""
    rng = random.Random(seed)
    by = collections.defaultdict(list)
    for i, g in enumerate(groups):
        by[g].append(i)
    keys = sorted(by)
    out = {k: [] for k in ('acc', 'tpr', 'fpr', 'f1', 'kappa')}
    for _ in range(B):
        pick = [keys[rng.randrange(len(keys))] for _ in keys]
        idx = [i for g in pick for i in by[g]]
        m = _metric_values([truth[i] for i in idx], [pred[i] for i in idx])
        for k in out:
            if m[k] is not None:
                out[k].append(m[k])
    ci = {}
    for k, v in out.items():
        v.sort()
        ci[k] = [round(v[int(0.025 * len(v))], 4), round(v[int(0.975 * len(v)) - 1], 4)] if v else None
    return {'groups': len(keys), 'ci': ci}


def _permutation_test(truth, pred, B=20000, seed=20261225):
    rng = random.Random(seed)
    obs = _metric_values(truth, pred)
    ge_acc = ge_kappa = 0
    ts = list(truth)
    for _ in range(B):
        rng.shuffle(ts)
        m = _metric_values(ts, pred)
        if m['acc'] + 1e-12 >= obs['acc']:
            ge_acc += 1
        if m['kappa'] is not None and obs['kappa'] is not None and m['kappa'] + 1e-12 >= obs['kappa']:
            ge_kappa += 1
    return {'B': B, 'p_acc': round((1 + ge_acc) / (B + 1), 6),
            'p_kappa': round((1 + ge_kappa) / (B + 1), 6),
            'observed_acc': round(obs['acc'], 4),
            'observed_kappa': round(obs['kappa'], 4)}


def _mcnemar_exact(b, c):
    """Exact two-sided McNemar p for discordant counts b, c."""
    n = b + c
    if n == 0:
        return 1.0
    m = min(b, c)
    tail = sum(math.comb(n, k) for k in range(m + 1)) / (2 ** n)
    return min(1.0, 2 * tail)


def _paired_bootstrap_diff(truth, pred_a, pred_b, B=20000, seed=20261227):
    """Bootstrap 95% CI for accuracy(a) - accuracy(b) and kappa(a) - kappa(b)."""
    rng = random.Random(seed)
    n = len(truth)
    da, dk = [], []
    for _ in range(B):
        idx = [rng.randrange(n) for _ in range(n)]
        t = [truth[i] for i in idx]
        pa = [pred_a[i] for i in idx]
        pb = [pred_b[i] for i in idx]
        ma, mb = _metric_values(t, pa), _metric_values(t, pb)
        da.append(ma['acc'] - mb['acc'])
        if ma['kappa'] is not None and mb['kappa'] is not None:
            dk.append(ma['kappa'] - mb['kappa'])
    da.sort(); dk.sort()
    out = {'acc_diff': [round(da[int(0.025 * len(da))], 4), round(da[int(0.975 * len(da)) - 1], 4)]}
    if dk:
        out['kappa_diff'] = [round(dk[int(0.025 * len(dk))], 4), round(dk[int(0.975 * len(dk)) - 1], 4)]
    return out


def _mcnemar_summary(truth, pred_a, pred_b, label_a, label_b):
    a_right = [bool(t) == bool(p) for t, p in zip(truth, pred_a)]
    b_right = [bool(t) == bool(p) for t, p in zip(truth, pred_b)]
    only_a = sum(x and not y for x, y in zip(a_right, b_right))
    only_b = sum(y and not x for x, y in zip(a_right, b_right))
    return {'compared': f'{label_a} vs {label_b}', 'only_a_correct': only_a, 'only_b_correct': only_b,
            'discordant': only_a + only_b, 'exact_p': round(_mcnemar_exact(only_a, only_b), 6),
            'acc_a': round(sum(a_right) / len(truth), 4), 'acc_b': round(sum(b_right) / len(truth), 4),
            'paired_bootstrap': _paired_bootstrap_diff(truth, pred_a, pred_b)}


def _full_stats(truth, pred, groups=None):
    m = _metric_values(truth, pred)
    c = m['confusion']
    n = len(truth)
    out = {
        'n': n, 'confusion': c,
        'accuracy': round(m['acc'], 4), 'accuracy_wilson': _wilson(c['tp'] + c['tn'], n),
        'accuracy_cp': _cp_ci(c['tp'] + c['tn'], n),
        'kappa': round(m['kappa'], 4) if m['kappa'] is not None else None,
        'tpr': round(m['tpr'], 4) if m['tpr'] is not None else None,
        'tpr_wilson': _wilson(c['tp'], c['tp'] + c['fn']) if c['tp'] + c['fn'] else None,
        'tpr_cp': _cp_ci(c['tp'], c['tp'] + c['fn']) if c['tp'] + c['fn'] else None,
        'fpr': round(m['fpr'], 4) if m['fpr'] is not None else None,
        'fpr_wilson': _wilson(c['fp'], c['fp'] + c['tn']) if c['fp'] + c['tn'] else None,
        'fpr_cp': _cp_ci(c['fp'], c['fp'] + c['tn']) if c['fp'] + c['tn'] else None,
        'ppv': round(m['ppv'], 4) if m['ppv'] is not None else None,
        'ppv_wilson': _wilson(c['tp'], c['tp'] + c['fp']) if c['tp'] + c['fp'] else None,
        'npv': round(m['npv'], 4) if m['npv'] is not None else None,
        'npv_wilson': _wilson(c['tn'], c['tn'] + c['fn']) if c['tn'] + c['fn'] else None,
        'f1': round(m['f1'], 4) if m['f1'] is not None else None,
        'item_bootstrap_ci': _bootstrap_item(truth, pred),
    }
    if groups is not None:
        out['cluster_bootstrap'] = _bootstrap_cluster(truth, pred, groups)
    out['permutation'] = _permutation_test(truth, pred)
    return out


def evaluate_benchmark(results=RES):
    sha_before = _sha256_file(HERE / 'verifier_gate.py')
    if sha_before != FROZEN_VERIFIER_GATE_SHA256:
        raise RuntimeError('verifier_gate.py is not the frozen baseline')
    sources = load_benchmark_sources(results)
    items, cov_items = build_benchmark(sources)
    # ---- explanation-level benchmark ----
    per_rule = collections.Counter()
    per_family, per_template, per_source = (collections.defaultdict(collections.Counter)
                                            for _ in range(3))
    tp = fp = fn = tn = 0
    target_hit = 0
    repair_clean = blocked = 0
    decision_unchanged = 0
    fp_examples = []
    clean_templates = collections.Counter()
    clean_templates_flagged = collections.Counter()
    for it in items:
        ev, allowed = sources[it['source']]
        ans = {'config': it['config'], 'cited_ids': it['cited_ids'], 'explanation': it['explanation']}
        g = vg.gate_answer(ans, ev, allowed)
        rules = g['flagged_rules']
        flagged = bool(g['flags'])
        it['gate_rules'] = rules
        it['target_hit'] = bool(it['kind'] == 'violation' and it['target_rule'] in rules)
        if it['kind'] == 'violation':
            per_family[it['family']]['n'] += 1
            per_family[it['family']]['any_flag'] += int(flagged)
            per_family[it['family']]['target_hit'] += int(it['target_hit'])
            per_template[it['template']]['n'] += 1
            per_template[it['template']]['any_flag'] += int(flagged)
            per_template[it['template']]['target_hit'] += int(it['target_hit'])
            for r in rules:
                per_family[it['family']]['extra_' + r] += int(r != it['target_rule'])
            if flagged:
                tp += 1
                target_hit += int(it['target_hit'])
                if not g['remaining']:
                    repair_clean += 1
                else:
                    blocked += 1
            else:
                fn += 1
        else:
            per_family['clean']['n'] += 1
            per_template[it['template']]['n'] += 1
            clean_templates[it['template']] += 1
            if flagged:
                fp += 1
                clean_templates_flagged[it['template']] += 1
                per_family['clean']['any_flag'] += 1
                per_template[it['template']]['any_flag'] += 1
                fp_examples.append({'id': it['id'], 'source': it['source'], 'template': it['template'],
                                    'explanation': it['explanation'], 'rules': rules,
                                    'repair': g['repaired_explanation']})
            else:
                tn += 1
            per_template[it['template']]['false_flags'] += int(flagged)
        per_source[it['source']]['n'] += 1
        per_source[it['source']]['flagged'] += int(flagged)
        per_source[it['source']]['pos'] += int(it['kind'] == 'violation')
        per_source[it['source']]['pos_flagged'] += int(it['kind'] == 'violation' and flagged)
        per_source[it['source']]['neg'] += int(it['kind'] == 'clean')
        per_source[it['source']]['neg_flagged'] += int(it['kind'] == 'clean' and flagged)
        if g['repaired_answer']['config'] == it['config']:
            decision_unchanged += 1
        for r in rules:
            per_rule[r] += 1

    n_pos = tp + fn
    n_neg = fp + tn
    acc = (tp + tn) / len(items)
    tpr = tp / n_pos
    fpr = fp / n_neg
    ppv = tp / (tp + fp) if (tp + fp) else 0.0
    f1 = 2 * tp / (2 * tp + fp + fn)
    kappa = _kappa([it['kind'] == 'violation' for it in items],
                   [bool(it['gate_rules']) for it in items])
    bench = {
        'n': len(items), 'positives': n_pos, 'negatives': n_neg,
        'n_sources': len(sources), 'sources': sorted(sources),
        'confusion': {'tp': tp, 'fp': fp, 'fn': fn, 'tn': tn},
        'tpr': round(tpr, 4), 'tpr_wilson': _wilson(tp, n_pos), 'tpr_cp': _cp_ci(tp, n_pos),
        'fpr': round(fpr, 4), 'fpr_wilson': _wilson(fp, n_neg), 'fpr_cp': _cp_ci(fp, n_neg),
        'ppv': round(ppv, 4), 'ppv_wilson': _wilson(tp, tp + fp),
        'f1': round(f1, 4), 'accuracy': round(acc, 4),
        'accuracy_wilson': _wilson(tp + tn, len(items)),
        'kappa': round(kappa, 4),
        'balanced_accuracy': round((tpr + (1 - fpr)) / 2, 4),
        'target_rule_detection': {'hits': target_hit, 'n': n_pos,
                                  'rate': round(target_hit / n_pos, 4),
                                  'wilson': _wilson(target_hit, n_pos), 'cp': _cp_ci(target_hit, n_pos)},
        'bootstrap': _bootstrap_item([it['kind'] == 'violation' for it in items],
                                     [bool(it['gate_rules']) for it in items]),
        'repair': {'flagged': tp, 'repaired_clean': repair_clean, 'blocked': blocked},
        'decision_unchanged': decision_unchanged,
        'per_family': {k: dict(v) for k, v in sorted(per_family.items())},
        'per_template': {k: dict(v) for k, v in sorted(per_template.items())},
        'per_source': {k: dict(v) for k, v in sorted(per_source.items())},
        'rules': dict(per_rule),
        'clean_template_totals': dict(clean_templates),
        'clean_template_false_flags': dict(clean_templates_flagged),
        'false_positive_examples': fp_examples,
    }
    # ---- coverage channel ----
    cstats = collections.Counter()
    c_decision = 0
    cov_examples = {'fp': [], 'fn': []}
    for it in cov_items:
        ev, allowed = sources[it['source']]
        ans = {'config': it['config'], 'cited_ids': it['cited_ids'], 'explanation': it['explanation']}
        g = vg.gate_answer(ans, ev, allowed)
        flagged = bool(g['coverage'])
        pos = it['kind'] == 'coverage_pos'
        cstats['n'] += 1
        cstats['pos' if pos else 'neg'] += 1
        cstats['flagged' if flagged else 'unflagged'] += 1
        cstats['tp' if (pos and flagged) else 'fn' if pos else 'fp' if flagged else 'tn'] += 1
        if pos and flagged and g['coverage_after'] is None:
            cstats['pos_repaired'] += 1
        if (pos and not flagged) and len(cov_examples['fn']) < 5:
            cov_examples['fn'].append(it['id'])
        if (not pos) and flagged and len(cov_examples['fp']) < 5:
            cov_examples['fp'].append(it['id'])
        if g['repaired_answer']['config'] == it['config']:
            c_decision += 1
    cpos = cstats['pos']; cneg = cstats['neg']
    coverage = {
        'n': cstats['n'], 'positives': cpos, 'negatives': cneg,
        'confusion': {'tp': cstats['tp'], 'fp': cstats['fp'], 'fn': cstats['fn'], 'tn': cstats['tn']},
        'tpr': round(cstats['tp'] / cpos, 4) if cpos else None,
        'tpr_wilson': _wilson(cstats['tp'], cpos), 'tpr_cp': _cp_ci(cstats['tp'], cpos),
        'fpr': round(cstats['fp'] / cneg, 4) if cneg else None,
        'fpr_wilson': _wilson(cstats['fp'], cneg), 'fpr_cp': _cp_ci(cstats['fp'], cneg),
        'repaired': cstats['pos_repaired'],
        'decision_unchanged': c_decision,
        'examples_false_neg': cov_examples['fn'], 'examples_false_pos': cov_examples['fp'],
    }
    return {'frozen_verifier_gate_sha256': sha_before, 'baseline_commit': BASELINE_COMMIT,
            'benchmark': bench, 'coverage_channel': coverage}


# ---------------------------------------------------------------------------
# Further unseen conditions (automatic statistics only)
# ---------------------------------------------------------------------------
def _run_gate_records(records, context_fn=None):
    stats = collections.Counter()
    items = []
    for r in records:
        if r.get('status') != 'valid' or not isinstance(r.get('answer'), dict):
            stats['invalid'] += 1
            continue
        if 'evidence' in r and 'allowed' in r:
            ev, allowed = r['evidence'], r['allowed']
        elif context_fn is not None:
            ev, allowed = context_fn(r)
        else:
            ans0, ev, allowed = vgh._ctx_answer(r)
        ans = r['answer']
        g = vg.gate_answer(ans, ev, allowed)
        stats['n'] += 1
        fl = bool(g['flags'])
        if fl:
            stats['flagged'] += 1
            if not g['remaining']:
                stats['repaired_clean'] += 1
            else:
                stats['blocked'] += 1
        else:
            stats['passed'] += 1
        if g['incomplete']:
            stats['abstain_incomplete'] += 1
        if g['coverage']:
            stats['coverage_flagged'] += 1
            if g['coverage_after'] is None:
                stats['coverage_repaired'] += 1
        if g['repaired_answer']['config'] == ans.get('config'):
            stats['decision_unchanged'] += 1
        items.append({'flagged': fl, 'remaining': bool(g['remaining']), 'incomplete': bool(g['incomplete']),
                      'rules': g['flagged_rules']})
    out = {k: stats.get(k, 0) for k in ('invalid', 'n', 'flagged', 'passed', 'repaired_clean', 'blocked',
                                        'abstain_incomplete', 'coverage_flagged', 'coverage_repaired',
                                        'decision_unchanged')}
    out['rule_families'] = dict(collections.Counter(r for it in items for r in it['rules']))
    return out, items


def evaluate_extended_unseen(results=RES):
    results = Path(results)
    # ---- main-audit evidence-ablated / matched-deletion conditions (distinct) ----
    dirs = [('Qwen2.5-7B', 'qwen2.5-7b'), ('Llama-3.1-8B', 'llama3.1-8b'),
            ('Qwen2.5-14B', 'qwen2.5-14b'), ('Phi-4', 'phi-4'),
            ('Llama-3.3-70B', 'api-llama3.3-70b'), ('Qwen3-235B', 'api-qwen3-235b'),
            ('DeepSeek-V3.2', 'api-deepseek-v3.2'), ('Nemotron-3-Ultra-550B', 'api-nemotron3-ultra-550b'),
            ('Gemini-3.8-Flash', 'api-gemini-3.8-flash'), ('Gemini-3.1-Pro', 'api-gemini-3.1-pro')]
    main_items = {}
    variant_counts = collections.Counter()
    for name, d in dirs:
        for r in json.loads((results / f'model-audit-{d}/records.json').read_text()):
            if r.get('status') != 'valid' or not isinstance(r.get('answer'), dict):
                continue
            if r.get('variant') == 'model_only':
                continue
            ctx = json.loads(r['prompt'])
            ev = ctx.get('evidence', [])
            allowed = ctx.get('allowed_configs', [])
            ans = r['answer']
            key = (hashlib.sha256(json.dumps(ev, sort_keys=True).encode()).hexdigest(),
                   ans.get('explanation'))
            if key in main_items:
                continue
            variant_counts[r.get('variant')] += 1
            main_items[key] = {'variant': r.get('variant'), 'answer': ans, 'evidence': ev,
                               'allowed': allowed, 'model': name, 'seed': r.get('seed'),
                               'status': 'valid'}
    full = [v for v in main_items.values() if v['variant'] == 'full']
    controlled = [v for v in main_items.values() if v['variant'] != 'full']
    main_stats, _ = _run_gate_records(controlled)
    main_stats['distinct_by_variant'] = dict(variant_counts)
    full_stats, _ = _run_gate_records(full)
    # ---- reasoning-toggle answers (20 valid) ----
    reasoning = [json.loads(x) for x in (results / 'reasoning-models/records.jsonl').read_text().splitlines()
                 if x.strip()]
    r_stats, _ = _run_gate_records(reasoning)
    r_stats['arms'] = sorted({r.get('arm') for r in reasoning if r.get('status') == 'valid'})
    # ---- combined new automatic set ----
    combined = collections.Counter()
    for src in (main_stats, r_stats):
        for f in ('n', 'flagged', 'passed', 'repaired_clean', 'blocked', 'abstain_incomplete',
                  'coverage_flagged', 'coverage_repaired', 'decision_unchanged'):
            combined[f] += src.get(f, 0)
    return {'main_audit_controlled_conditions': main_stats, 'main_audit_full_context': full_stats,
            'reasoning_toggles': r_stats, 'new_unseen_total': dict(combined)}


# ---------------------------------------------------------------------------
# Exact/resampling statistics, strata, ablation and threshold sensitivity
# ---------------------------------------------------------------------------
def _blind60_items(results, paper):
    items = vg.blind_items(results, paper)
    key = json.loads((Path(paper) / 'annotation-variant-blind/variant-blind-60-key.json').read_text())
    by_id = {x['id']: x for x in key['items']}
    out = []
    for it in items:
        g = vg.gate_answer(it['answer'], it['evidence'], it['allowed'])
        k = by_id[it['id']]
        j = k['judges'].get('Gemini-3.1-Flash-Lite')
        out.append({'id': it['id'], 'truth': bool(it['human']),
                    'flags': g['flags'], 'rules': g['flagged_rules'],
                    'incomplete': bool(g['incomplete']), 'flagged': bool(g['flags']),
                    'proxy': bool(it['proxy_flag']), 'judge': (None if j is None else bool(j)),
                    'model': k.get('model'), 'source': it['source']})
    return out


def _taskb_items(results, paper):
    rows = list(csv.DictReader((Path(paper) / 'annotation-round3/taskB-sqlite.csv').open(encoding='utf-8')))
    key = {x['id']: x for x in json.loads((Path(paper) / 'annotation-round3/taskB-key.json').read_text())}
    recs = [json.loads(x) for x in (Path(results) / 'domain-sqlite/records.jsonl').read_text().splitlines()
            if x.strip()]
    idx = {}
    for r in recs:
        if r.get('status') == 'valid' and isinstance(r.get('answer'), dict):
            idx[(r['model'], str(r['seed']), r.get('variant'))] = r
    rev = list(csv.DictReader((Path(results) / 'domain-sqlite/explanations-for-review.csv').open(encoding='utf-8')))
    revmap = {(r['model'], r['seed']): r for r in rev}
    out = []
    for row in rows:
        k = key[row['id']]
        r = idx[(k['model'], str(k['seed']), 'full')]
        ans, ev, allowed = vgh._ctx_answer(r)
        g = vg.gate_answer(ans, ev, allowed)
        rv = revmap[(k['model'], str(k['seed']))]
        proxy = (rv['overstated_proxy'] == 'True' or rv['range_errors'] != '[]'
                 or rv['unsupported_numbers'] != '[]')
        out.append({'id': row['id'], 'truth': row['contains_misstatement'].strip().lower() == 'yes',
                    'flags': g['flags'], 'rules': g['flagged_rules'],
                    'incomplete': bool(g['incomplete']), 'flagged': bool(g['flags']),
                    'proxy': bool(proxy), 'judge': None, 'model': k['model'], 'source': 'sqlite'})
    return out


def _strata(items):
    out = {}
    for name, sel in (('complete', lambda it: not it['incomplete']),
                      ('incomplete_abstain', lambda it: it['incomplete'])):
        sub = [it for it in items if sel(it)]
        truth = [it['truth'] for it in sub]
        pred = [it['flagged'] for it in sub]
        c = _confusion(truth, pred)
        pos_n = c['tp'] + c['fn']
        neg_n = c['fp'] + c['tn']
        f1 = 2 * c['tp'] / (2 * c['tp'] + c['fp'] + c['fn']) if (2 * c['tp'] + c['fp'] + c['fn']) else None
        out[name] = {'n': len(sub), 'human_positive': sum(truth), 'flagged': sum(pred),
                     'confusion': c, 'agreement': round((c['tp'] + c['tn']) / len(sub), 4) if sub else None,
                     'agreement_wilson': _wilson(c['tp'] + c['tn'], len(sub)),
                     'tpr': round(c['tp'] / pos_n, 4) if pos_n else None,
                     'tpr_wilson': _wilson(c['tp'], pos_n) if pos_n else None,
                     'fpr': round(c['fp'] / neg_n, 4) if neg_n else None,
                     'fpr_wilson': _wilson(c['fp'], neg_n) if neg_n else None,
                     'f1': round(f1, 4) if f1 is not None else None,
                     'kappa': round(_kappa(truth, pred), 4) if sub else None}
    return out


def _ablation(items, families):
    truth = [it['truth'] for it in items]
    out = {}
    for r in families:
        pred_only = [any(f['rule'] == r for f in it['flags']) for it in items]
        pred_without = [any(f['rule'] != r for f in it['flags']) for it in items]
        def m(pred):
            c = _confusion(truth, pred)
            return {'tp': c['tp'], 'fp': c['fp'], 'fn': c['fn'], 'tn': c['tn'],
                    'agreement': round((c['tp'] + c['tn']) / len(items), 4),
                    'kappa': round(_kappa(truth, pred), 4),
                    'tpr': round(c['tp'] / (c['tp'] + c['fn']), 4) if c['tp'] + c['fn'] else None,
                    'fpr': round(c['fp'] / (c['fp'] + c['tn']), 4) if c['fp'] + c['tn'] else None}
        out[r] = {'only': m(pred_only), 'without': m(pred_without)}
    return out


def _quantifier_threshold(items):
    truth = [it['truth'] for it in items]
    out = {}
    for tol in (0, 1, 2, 3):
        pred = []
        for it in items:
            keep = False
            for f in it['flags']:
                if f['rule'] == 'quantifier_overstatement' and f.get('wins') is not None \
                        and f.get('blocks') and f['wins'] >= f['blocks'] - tol:
                    continue
                keep = True
                break
            pred.append(keep)
        c = _confusion(truth, pred)
        out[str(tol)] = {'tp': c['tp'], 'fp': c['fp'], 'fn': c['fn'], 'tn': c['tn'],
                         'agreement': round((c['tp'] + c['tn']) / len(items), 4),
                         'kappa': round(_kappa(truth, pred), 4),
                         'tpr': round(c['tp'] / (c['tp'] + c['fn']), 4) if c['tp'] + c['fn'] else None,
                         'fpr': round(c['fp'] / (c['fp'] + c['tn']), 4) if c['fp'] + c['tn'] else None}
    return out


def evaluate_statistics(results=RES, paper=PAPER):
    blind = _blind60_items(results, paper)
    taskb = _taskb_items(results, paper)
    fams = sorted({r for it in blind + taskb for r in it['rules']})
    out = {}
    for name, items in (('blind60', blind), ('taskb27', taskb)):
        truth = [it['truth'] for it in items]
        pred = [it['flagged'] for it in items]
        proxy = [it['proxy'] for it in items]
        groups = [it['model'] for it in items]
        c = _confusion(truth, pred)
        entry = _full_stats(truth, pred, groups=groups)
        entry['accepted_purity'] = {
            'n': sum(not p for p in pred), 'human_positive': sum(t for t, p in zip(truth, pred) if not p),
            'rate_wilson': _wilson(sum(t for t, p in zip(truth, pred) if not p), max(1, sum(not p for p in pred))),
            'upper_wilson': _wilson(sum(t for t, p in zip(truth, pred) if not p),
                                    max(1, sum(not p for p in pred)))[2]}
        entry['flagged_purity'] = {
            'n': sum(pred), 'human_positive': sum(t for t, p in zip(truth, pred) if p),
            'rate_wilson': _wilson(sum(t for t, p in zip(truth, pred) if p), max(1, sum(pred)))}
        entry['mcnemar_vs_proxy'] = _mcnemar_summary(truth, pred, proxy, name, 'automatic proxy')
        if all(it['judge'] is not None for it in items):
            judge = [it['judge'] for it in items]
            entry['mcnemar_vs_judge_gemini_3_1_flash_lite'] = _mcnemar_summary(
                truth, pred, judge, name, 'Gemini-3.1-Flash-Lite judge')
        entry['strata'] = _strata(items)
        entry['rule_ablation'] = _ablation(items, fams)
        entry['quantifier_threshold'] = _quantifier_threshold(items)
        out[name] = entry
    return out


FAMILY_LABELS = [
    ('unsupported_number', 'Unsupported number'),
    ('wrong_unit', 'Wrong unit'),
    ('range_error', 'Range'),
    ('table_attribution', 'Table attribution'),
    ('superlative_error', 'Superlative'),
    ('significance_claim', 'Significance'),
    ('quantifier_overstatement', 'Quantifier'),
    ('comparison_error', 'Comparison (matched)'),
    ('comparison_paraphrase', 'Comparison (paraphrase)'),
]


def write_tex(res, path, stats_path=None):
    b = res['benchmark']
    lines = [
        r'\begin{tabular}{@{}lrrrr@{}}',
        r'\toprule',
        r'\textbf{Statement family ($n=24$ each)} & $n$ & Flagged & Target rule & TPR [95\% CI] \\',
        r'\midrule',
    ]
    for fam, label in FAMILY_LABELS:
        d = b['per_family'].get(fam, {})
        n = d.get('n', 0); hit = d.get('target_hit', 0); anyf = d.get('any_flag', 0)
        lo, hi = _wilson(hit, n)[1:] if n else [0, 0, 0]
        lines.append(f"{label} & {n} & {anyf}/{n} & {hit}/{n} & {hit/n*100:.1f}\\% [{lo*100:.0f}--{hi*100:.0f}] \\\\")
    c = b['confusion']
    lines += [
        r'\midrule',
        f"All rule violations & {b['positives']} & {c['tp']}/{b['positives']} & {b['target_rule_detection']['hits']}/{b['positives']} & {b['tpr']*100:.1f}\\% \\\\",
        f"True statements (clean) & {b['negatives']} & {c['fp']}/{b['negatives']} & -- & FPR {b['fpr']*100:.1f}\\% \\\\",
        f"All 432 statements & {b['n']} & {c['tp'] + c['fp']}/{b['n']} & -- & acc {b['accuracy']*100:.1f}\\%, $\\kappa={b['kappa']:.2f}$ \\\\",
        r'\bottomrule',
        r'\end{tabular}',
    ]
    Path(path).write_text('\n'.join(lines) + '\n')
    if stats_path is not None:
        s = res['statistics']
        rows = [('Blind 60 (all)', 'blind60', None), ('Blind 60 complete', 'blind60', 'complete'),
                ('Blind 60 incomplete', 'blind60', 'incomplete_abstain'),
                ('SQLite Task B (all)', 'taskb27', None), ('Task B complete', 'taskb27', 'complete'),
                ('Task B incomplete', 'taskb27', 'incomplete_abstain')]
        out = [
            r'\begin{tabular}{@{}lrrrrrr@{}}',
            r'\toprule',
            r'\textbf{Labelled set (LLM / human)} & $n$ & Acc.\ [95\% CI] & TPR [CI] & FPR [CI] & $F_1$ & $\kappa$ \\',
            r'\midrule',
        ]
        for label, k, stratum in rows:
            d = s[k]
            if stratum:
                d = d['strata'][stratum]
                if d.get('n', 0) == 0:
                    continue
                aw = d['agreement_wilson']; tw = d['tpr_wilson']; fw = d['fpr_wilson']
                acc = d['agreement']; tpr = d['tpr']; fpr = d['fpr']; f1 = d['f1']; kap = d['kappa']
            else:
                aw = d['accuracy_wilson']; tw = d['tpr_wilson']; fw = d['fpr_wilson']
                acc = d['accuracy']; tpr = d['tpr']; fpr = d['fpr']; f1 = d['f1']; kap = d['kappa']
            out.append(f"{label} & {d['n']} & {acc*100:.1f}\\% [{aw[1]*100:.0f}--{aw[2]*100:.0f}] & "
                       f"{tpr*100:.1f}\\% [{tw[1]*100:.0f}--{tw[2]*100:.0f}] & "
                       f"{fpr*100:.1f}\\% [{fw[1]*100:.0f}--{fw[2]*100:.0f}] & "
                       f"{(f1 or 0):.2f} & {(kap or 0):.2f} \\\\")
            if label == 'Blind 60 incomplete':
                out.append(r'\midrule')
        out += [r'\bottomrule', r'\end{tabular}']
        Path(stats_path).write_text('\n'.join(out) + '\n')


def evaluate(results=RES, paper=PAPER):
    sha_before = _sha256_file(HERE / 'verifier_gate.py')
    if sha_before != FROZEN_VERIFIER_GATE_SHA256:
        raise RuntimeError('verifier_gate.py is not the frozen baseline')
    out = {}
    out['frozen'] = {'verifier_gate_sha256': sha_before, 'baseline_commit': BASELINE_COMMIT,
                     'verifier_gate_heldout_sha256': _sha256_file(HERE / 'verifier_gate_heldout.py'),
                     'variant_claim_audit_sha256': _sha256_file(HERE / 'variant_claim_audit.py')}
    bench_res = evaluate_benchmark(results)
    out['benchmark'] = bench_res['benchmark']
    out['coverage_channel'] = bench_res['coverage_channel']
    out['extended_unseen'] = evaluate_extended_unseen(results)
    out['statistics'] = evaluate_statistics(results, paper)
    sha_after = _sha256_file(HERE / 'verifier_gate.py')
    out['frozen']['verifier_gate_sha256_after'] = sha_after
    out['frozen']['unchanged'] = (sha_before == sha_after == FROZEN_VERIFIER_GATE_SHA256)
    return out


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    e = sub.add_parser('evaluate')
    e.add_argument('--out', type=Path, default=HERE / 'results/gate-stress')
    e.add_argument('--tex', type=Path, default=None)
    e.add_argument('--stats-tex', type=Path, default=None)
    e.add_argument('--results', type=Path, default=RES)
    e.add_argument('--paper', type=Path, default=PAPER)
    a = ap.parse_args()
    res = evaluate(a.results, a.paper)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / 'summary.json').write_text(json.dumps(res, indent=2) + '\n')
    if a.tex:
        write_tex(res, a.tex, a.stats_tex)
    b = res['benchmark']
    print('frozen', res['frozen'])
    print('benchmark', {k: b[k] for k in ('n', 'positives', 'negatives', 'confusion', 'tpr', 'fpr',
                                           'ppv', 'f1', 'accuracy', 'kappa', 'balanced_accuracy',
                                           'target_rule_detection', 'repair', 'decision_unchanged')})
    print('per_family')
    for k, d in sorted(b['per_family'].items()):
        print(' ', k, d)
    print('clean flags', b['clean_template_false_flags'], 'of', sum(b['clean_template_totals'].values()))
    print('coverage', res['coverage_channel'])
    print('extended unseen', res['extended_unseen']['new_unseen_total'],
          res['extended_unseen']['main_audit_controlled_conditions'],
          res['extended_unseen']['reasoning_toggles'])
    for k in ('blind60', 'taskb27'):
        s = res['statistics'][k]
        print('\nSTAT', k, {x: s[x] for x in ('n', 'confusion', 'accuracy', 'accuracy_wilson', 'accuracy_cp',
                                             'kappa', 'tpr', 'tpr_wilson', 'tpr_cp', 'fpr', 'fpr_wilson', 'fpr_cp',
                                             'ppv', 'npv', 'f1')})
        print(' accepted', s['accepted_purity'], 'flagged', s['flagged_purity'])
        print(' mcnemar proxy', s['mcnemar_vs_proxy'])
        if 'mcnemar_vs_judge_gemini_3_1_flash_lite' in s:
            print(' mcnemar judge', s['mcnemar_vs_judge_gemini_3_1_flash_lite'])
        print(' strata', s['strata'])
        print(' permutation', s['permutation'])
        print(' cluster bootstrap', s.get('cluster_bootstrap'))
        print(' ablation keys', {r: (d['only']['kappa'], d['without']['kappa']) for r, d in s['rule_ablation'].items()})
        print(' threshold', s['quantifier_threshold'])


if __name__ == '__main__':
    main()
