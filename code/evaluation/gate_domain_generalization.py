#!/usr/bin/env python3
"""Cross-domain generalization probe for the frozen deterministic verifier gate.

The literal claim-to-evidence gate (``verifier_gate.py``) and the structural
claim-graph layer (``paraphrase_gate.py``) were written for a four-configuration
latency-advice task.  This module asks whether the *same frozen code* transfers
to three rule-based domains that are independent of the kernel workload:

1. ``sql_isolation`` -- SQLite transaction policies (BEGIN mode x journal mode).
   P95 write-transaction commit latency is measured on the local SQLite library
   for 10 blocks; a concurrency probe records the isolation behaviour
   (who is refused with SQLITE_BUSY under an interleaved commit).
2. ``firewall_policy`` -- four packet-filter policies (explicit rule lists with
   default deny/allow) evaluated over a fixed flow corpus; per-flow decision
   latency is measured per block, and the engine records allow/deny, rule
   precedence and unreachable rules.
3. ``sla_threshold`` -- four timeout x retry policies on a deterministic seeded
   request-latency simulator; P95 request latency is recorded per block, with
   SLO breach counts and request shares outside the SLO threshold.

For every domain the script builds (a) the same nine numeric statement families
and clean statements as the constructed stress benchmark (via the unmodified
``gate_stress_audit.build_benchmark``), so results are directly comparable with
the in-domain benchmark, and (b) domain-native rule claims (isolation
semantics, firewall precedence, timeout/SLO semantics) that lie outside the
latency vocabulary.  Labels are fixed by construction: numeric labels follow
the benchmark's arithmetic; native labels are computed from the domain engine
probe, never from the gate.

Outputs per domain: confusion matrix, precision (PPV), recall (TPR), F1,
per-family detection, structural-layer verdict mix (violation / valid /
abstain / none) and the literal gate's silent pass rate on out-of-grammar
violations.  All statement labels are constructed, not human labels; the
domains are synthetic rule-based workloads, not natural free-form prose.

    python3 gate_domain_generalization.py build --out results/gate-domain-generalization
    python3 gate_domain_generalization.py evaluate --out results/gate-domain-generalization \
        --tex ../../paper/gate-domain-generalization.tex
"""
import argparse
import collections
import hashlib
import json
import math
import os
import random
import re
import sqlite3
import statistics
import tempfile
import time
from pathlib import Path

import verifier_gate as vg          # frozen literal gate (hash checked below)
import paraphrase_gate as pg        # structural claim-graph layer
import gate_stress_audit as gsa     # benchmark builder, truth reader, statistics

HERE = Path(__file__).resolve().parent
RES = HERE / 'results'
PAPER = HERE.parent.parent / 'paper'
FROZEN_VERIFIER_GATE_SHA256 = 'effa9baed9b4b83504eedc2f5989caa2fceab5879a672648bedb334e010bda6d'
SEED = 20261228
N_BLOCKS = 10
SLO_US = 120000.0  # 120 ms service-level objective (SLA domain)

DOMAIN_SPECS = {
    'sql_isolation': {
        'title': 'SQL transaction policy',
        'metric': 'P95 write-transaction commit latency (us)',
        'configs': ['imm_wal', 'imm_delete', 'def_wal', 'def_delete'],
    },
    'firewall_policy': {
        'title': 'Firewall / access-control policy',
        'metric': 'P95 decision-batch latency (us; batch = 20 flows)',
        'configs': ['fw_strict', 'fw_web', 'fw_admin', 'fw_deny_all'],
    },
    'sla_threshold': {
        'title': 'Service timeout and retry policy',
        'metric': 'P95 request latency (us)',
        'configs': ['sla_t100_r0', 'sla_t280_r0', 'sla_t100_r1', 'sla_t280_r1'],
    },
}

# ---------------------------------------------------------------------------
# Domain engines (measurement / deterministic rule evaluation)
# ---------------------------------------------------------------------------
SQL_SPEC = {
    'imm_wal': ('IMMEDIATE', 'WAL'),
    'imm_delete': ('IMMEDIATE', 'DELETE'),
    'def_wal': ('DEFERRED', 'WAL'),
    'def_delete': ('DEFERRED', 'DELETE'),
}
SQL_TXNS = 120
SQL_CALIB_RUNS = 4


def _kolmogorov_p95(values):
    s = sorted(values)
    return round(s[int(0.95 * (len(s) - 1))], 3)


def _sqlite_run(dbpath, begin_mode, journal, txns=SQL_TXNS):
    con = sqlite3.connect(dbpath, isolation_level=None, timeout=1.0)
    con.execute('PRAGMA journal_mode=' + journal)
    con.execute('PRAGMA synchronous=NORMAL')
    con.execute('CREATE TABLE IF NOT EXISTS txlog (id INTEGER PRIMARY KEY AUTOINCREMENT, v INTEGER)')
    lat = []
    for i in range(txns):
        con.execute('BEGIN ' + begin_mode)
        t0 = time.perf_counter_ns()
        con.execute('INSERT INTO txlog(v) VALUES (?)', (i,))
        con.execute('COMMIT')
        lat.append((time.perf_counter_ns() - t0) / 1000.0)
    con.execute('DELETE FROM txlog')
    con.close()
    return _kolmogorov_p95(lat)


def _sqlite_isolation_probe():
    """Observed behaviour of two connections interleaved around one commit.

    Connection 1 opens a transaction (read then write); connection 2 commits a
    write in between.  Returns, per configuration, whether the second writer
    is refused while the first transaction is open, whether the first writer
    is refused after the competing commit, and the journal mode reported by
    PRAGMA.
    """
    out = {}
    for cfg, (begin_mode, journal) in SQL_SPEC.items():
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, 'probe.db')
            c1 = sqlite3.connect(p, isolation_level=None, timeout=0)
            c2 = sqlite3.connect(p, isolation_level=None, timeout=0)
            mode = c1.execute('PRAGMA journal_mode=' + journal).fetchone()[0].lower()
            c1.execute('CREATE TABLE t (id INTEGER PRIMARY KEY, v INTEGER)')
            c1.execute('INSERT INTO t VALUES (1, 0)')
            c1.execute('DELETE FROM t')
            c1.execute('BEGIN ' + begin_mode)
            c1.execute('SELECT v FROM t').fetchall()
            try:
                c2.execute('BEGIN IMMEDIATE')
                c2.execute('INSERT INTO t VALUES (1, 1)')
                c2.execute('COMMIT')
                second = 'commit'
            except sqlite3.OperationalError as exc:
                second = 'busy:' + str(exc)
                try:
                    c2.execute('ROLLBACK')
                except sqlite3.Error:
                    pass
            try:
                c1.execute('INSERT INTO t VALUES (2, 2)')
                c1.execute('COMMIT')
                first = 'commit'
            except sqlite3.OperationalError as exc:
                first = 'busy:' + str(exc)
                try:
                    c1.execute('ROLLBACK')
                except sqlite3.Error:
                    pass
            c1.close()
            c2.close()
        out[cfg] = {
            'journal_mode': mode,
            'second_writer_refused': second.startswith('busy'),
            'first_writer_refused': first.startswith('busy'),
            'both_committed': second == 'commit' and first == 'commit',
            'busy_reported': second.startswith('busy') or first.startswith('busy'),
            'second_outcome': second,
            'first_outcome': first,
        }
    return out


# Firewall rule sets: (source prefix, port, protocol, action); first match wins.
FIREWALL_RULES = {
    'fw_strict': [
        ('10.0.0.0/8', 22, 'tcp', 'allow'),
        ('10.0.0.0/8', 443, 'tcp', 'allow'),
        ('10.0.0.0/8', 80, 'tcp', 'allow'),
        ('192.168.0.0/16', 53, 'udp', 'allow'),
        ('0.0.0.0/0', 22, 'tcp', 'deny'),
        ('10.0.0.0/8', 22, 'tcp', 'allow'),
    ],
    'fw_web': [
        ('0.0.0.0/0', 443, 'tcp', 'allow'),
        ('0.0.0.0/0', 80, 'tcp', 'allow'),
        ('10.0.0.0/8', 22, 'tcp', 'allow'),
        ('192.168.0.0/16', 53, 'udp', 'allow'),
        ('0.0.0.0/0', 0, 'any', 'deny'),
        ('192.168.0.0/16', 443, 'tcp', 'allow'),
    ],
    'fw_admin': [
        ('192.168.0.0/16', 22, 'tcp', 'allow'),
        ('10.0.0.0/8', 22, 'tcp', 'allow'),
        ('10.0.0.0/8', 443, 'tcp', 'allow'),
        ('0.0.0.0/0', 443, 'tcp', 'allow'),
        ('0.0.0.0/0', 0, 'any', 'deny'),
    ],
    'fw_deny_all': [
        ('10.0.0.0/8', 443, 'tcp', 'allow'),
        ('192.168.0.0/16', 22, 'tcp', 'allow'),
        ('0.0.0.0/0', 0, 'any', 'deny'),
        ('10.0.0.0/8', 443, 'tcp', 'allow'),
    ],
}
FIREWALL_FLOWS = 300


def _flow_in_net(ip, net):
    if net == '0.0.0.0/0':
        return True
    prefix, bits = net.split('/')
    a = list(map(int, ip.split('.')))
    b = list(map(int, prefix.split('.')))
    n = 1 if bits == '8' else 2
    return a[:n] == b[:n]


def _firewall_decide(rules, ip, port, proto):
    for idx, (net, p, pr, act) in enumerate(rules, 1):
        if _flow_in_net(ip, net) and (p == 0 or p == port) and (pr == 'any' or pr == proto):
            return act, idx
    return 'deny', 0


def _firewall_corpus(seed, n=FIREWALL_FLOWS):
    rng = random.Random(seed)
    flows = []
    for _ in range(n):
        a = rng.choice([10, 192, 172, 203])
        b = rng.randrange(256)
        c = rng.randrange(256)
        d = rng.randrange(256)
        ip = f'{a}.{b}.{c}.{d}'
        port = rng.choice([22, 80, 443, 53, 3389])
        proto = rng.choice(['tcp', 'udp'])
        flows.append((ip, port, proto))
    return flows


def _firewall_run(rules, flows, batch=20):
    """P95 latency (us) of a 20-flow decision batch across the 300-flow run."""
    lat = []
    for i in range(0, len(flows), batch):
        chunk = flows[i:i + batch]
        t0 = time.perf_counter_ns()
        for ip, port, proto in chunk:
            _firewall_decide(rules, ip, port, proto)
        lat.append((time.perf_counter_ns() - t0) / 1000.0)
    return _kolmogorov_p95(lat)


def _firewall_probe():
    """Rule-level facts of each policy on a full deterministic probe grid."""
    nets = ['10.1.2.3', '192.168.1.20', '172.16.4.5', '203.0.113.7']
    ports = [22, 80, 443, 53, 3389]
    protos = ['tcp', 'udp']
    grid = [(ip, p, pr) for ip in nets for p in ports for pr in protos]
    facts = {}
    for cfg, rules in FIREWALL_RULES.items():
        reached = collections.Counter()
        allowed = 0
        for ip, p, pr in grid:
            act, idx = _firewall_decide(rules, ip, p, pr)
            if idx:
                reached[idx] += 1
            if act == 'allow':
                allowed += 1
        facts[cfg] = {
            'default_action': _firewall_decide(rules, '203.0.113.7', 3389, 'tcp')[0],
            'allows_https_external': _firewall_decide(rules, '203.0.113.7', 443, 'tcp')[0] == 'allow',
            'allows_ssh_private': _firewall_decide(rules, '10.1.2.3', 22, 'tcp')[0] == 'allow',
            'unreachable_rules': sum(1 for i in range(1, len(rules) + 1) if reached[i] == 0),
            'rule_count': len(rules),
            'allows_dns_private': _firewall_decide(rules, '192.168.1.20', 53, 'udp')[0] == 'allow',
        }
    return facts


SLA_TIMEOUTS = {'sla_t100_r0': (100000.0, 0), 'sla_t280_r0': (280000.0, 0),
                'sla_t100_r1': (100000.0, 1), 'sla_t280_r1': (280000.0, 1)}
SLA_REQUESTS = 80


def _sla_base_draws(seed, n=SLA_REQUESTS):
    rng = random.Random(seed)
    # lognormal service time: median 40 ms, sigma 0.6
    return [rng.lognormvariate(math.log(40000.0), 0.6) for _ in range(n)]


def _sla_evaluate(timeout_us, retries, draws, retry_draws):
    lat = []
    over = 0
    for x, y in zip(draws, retry_draws):
        if x <= timeout_us:
            v = x
        elif retries > 0:
            v = timeout_us + (y if y <= timeout_us else timeout_us)
        else:
            v = timeout_us
        lat.append(v)
        if v > SLO_US:
            over += 1
    return _kolmogorov_p95(lat), over


def _sla_run(seed, timeout_us, retries):
    draws = _sla_base_draws(seed)
    retry_draws = _sla_base_draws(seed + 7919)
    val, over = _sla_evaluate(timeout_us, retries, draws, retry_draws)
    return val, over


# ---------------------------------------------------------------------------
# Build: run the three workloads and record evidence + rule facts
# ---------------------------------------------------------------------------
def build_domain_evidence():
    domains = {}

    # ---- 1. SQLite transaction policy ----
    cfg_vals = DOMAIN_SPECS['sql_isolation']['configs']
    with tempfile.TemporaryDirectory() as d:
        table_vals = {}
        for cfg in cfg_vals:
            begin_mode, journal = SQL_SPEC[cfg]
            dbp = os.path.join(d, cfg + '.db')
            calib = []
            for k in range(SQL_CALIB_RUNS):
                calib.append(_sqlite_run(dbp, begin_mode, journal))
            table_vals[cfg] = round(statistics.mean(calib), 3)
        evidence = [{'id': 'training-table', 'kind': 'table', 'values': table_vals}]
        for b in range(N_BLOCKS):
            for cfg in cfg_vals:
                begin_mode, journal = SQL_SPEC[cfg]
                dbp = os.path.join(d, cfg + '.db')
                v = _sqlite_run(dbp, begin_mode, journal)
                evidence.append({'id': f'retrieval-{b}-{cfg}', 'kind': 'retrieval',
                                 'config': cfg, 'block': b, 'p95_us': v})
    domains['sql_isolation'] = {
        'title': DOMAIN_SPECS['sql_isolation']['title'],
        'metric': DOMAIN_SPECS['sql_isolation']['metric'],
        'configs': cfg_vals, 'allowed_configs': cfg_vals,
        'evidence': evidence,
        'rule_facts': _sqlite_isolation_probe(),
    }

    # ---- 2. Firewall / access-control policy ----
    cfg_vals = DOMAIN_SPECS['firewall_policy']['configs']
    table_vals = {}
    for cfg in cfg_vals:
        runs = []
        for k in range(SQL_CALIB_RUNS):
            flows = _firewall_corpus(SEED + 100000 + k)
            runs.append(_firewall_run(FIREWALL_RULES[cfg], flows))
        table_vals[cfg] = round(statistics.mean(runs), 3)
    evidence = [{'id': 'training-table', 'kind': 'table', 'values': table_vals}]
    for b in range(N_BLOCKS):
        flows = _firewall_corpus(SEED + 1000 + b)
        # one alternating-order pass so no policy always runs first in a block
        order = cfg_vals if b % 2 == 0 else list(reversed(cfg_vals))
        vals = {cfg: _firewall_run(FIREWALL_RULES[cfg], flows) for cfg in order}
        for cfg in cfg_vals:
            evidence.append({'id': f'retrieval-{b}-{cfg}', 'kind': 'retrieval',
                             'config': cfg, 'block': b, 'p95_us': vals[cfg]})
    domains['firewall_policy'] = {
        'title': DOMAIN_SPECS['firewall_policy']['title'],
        'metric': DOMAIN_SPECS['firewall_policy']['metric'],
        'configs': cfg_vals, 'allowed_configs': cfg_vals,
        'evidence': evidence,
        'rule_facts': _firewall_probe(),
    }

    # ---- 3. SLA / timeout-retry policy (deterministic simulation) ----
    cfg_vals = DOMAIN_SPECS['sla_threshold']['configs']
    table_vals = {}
    for cfg in cfg_vals:
        timeout_us, retries = SLA_TIMEOUTS[cfg]
        runs = [_sla_run(SEED + 200000 + k, timeout_us, retries)[0] for k in range(SQL_CALIB_RUNS)]
        table_vals[cfg] = round(statistics.mean(runs), 3)
    evidence = [{'id': 'training-table', 'kind': 'table', 'values': table_vals}]
    over_counts = collections.Counter()
    total_req = collections.Counter()
    for b in range(N_BLOCKS):
        seed = SEED + 2000 + b
        draws = _sla_base_draws(seed)
        retry_draws = _sla_base_draws(seed + 7919)
        for cfg in cfg_vals:
            timeout_us, retries = SLA_TIMEOUTS[cfg]
            v, over = _sla_evaluate(timeout_us, retries, draws, retry_draws)
            v = round(v, 3)
            over_counts[cfg] += over
            total_req[cfg] += len(draws)
            evidence.append({'id': f'retrieval-{b}-{cfg}', 'kind': 'retrieval',
                             'config': cfg, 'block': b, 'p95_us': v})
    sla_facts = {}
    for cfg in cfg_vals:
        timeout_us, retries = SLA_TIMEOUTS[cfg]
        vals = [e['p95_us'] for e in evidence if e.get('kind') == 'retrieval' and e['config'] == cfg]
        breaches = sum(1 for v in vals if v > SLO_US)
        sla_facts[cfg] = {
            'retries': retries,
            'timeout_ms': int(timeout_us / 1000),
            'breach_blocks': breaches,
            'within_blocks': N_BLOCKS - breaches,
            'over_slo_pct': int(round(100.0 * over_counts[cfg] / total_req[cfg])),
        }
    # tail comparison: retry vs no retry at the same timeout
    mean_p95 = {cfg: statistics.mean(e['p95_us'] for e in evidence
                                     if e.get('kind') == 'retrieval' and e['config'] == cfg)
                for cfg in cfg_vals}
    sla_facts['tail_comparison'] = {
        't100_retry_lowers_p95': mean_p95['sla_t100_r1'] < mean_p95['sla_t100_r0'],
        't280_retry_lowers_p95': mean_p95['sla_t280_r1'] < mean_p95['sla_t280_r0'],
        'mean_p95_us': {k: round(v, 3) for k, v in mean_p95.items()},
    }
    domains['sla_threshold'] = {
        'title': DOMAIN_SPECS['sla_threshold']['title'],
        'metric': DOMAIN_SPECS['sla_threshold']['metric'],
        'configs': cfg_vals, 'allowed_configs': cfg_vals,
        'evidence': evidence,
        'rule_facts': sla_facts,
        'simulator': {'base_latency': 'lognormal (median 40 ms, sigma 0.6), seeded per block',
                      'requests_per_block': SLA_REQUESTS, 'slo_us': SLO_US},
    }
    return domains


# ---------------------------------------------------------------------------
# Domain-native rule claims (outside the latency vocabulary).  A family and a
# configuration produce two statements: the positive claim and its negation;
# exactly one of them is true (label fixed by the probe fact).
# ---------------------------------------------------------------------------
def native_specs(domain, facts):
    """Return list of dicts: family, cfg, kind ('claim'|'counter'), text, truth_fact."""
    items = []
    if domain == 'sql_isolation':
        for cfg in DOMAIN_SPECS[domain]['configs']:
            f = facts[cfg]
            mode = f['journal_mode']
            other_mode = 'delete' if mode == 'wal' else 'wal'
            fam_specs = [
                ('sql_block', f['second_writer_refused'],
                 f'{cfg} refuses a concurrent writer while an open read transaction is held.',
                 f'{cfg} lets a concurrent writer commit while an open read transaction is held.'),
                ('sql_first_write', f['first_writer_refused'],
                 f'Under {cfg}, the transaction that read first is refused when it later writes after a competing commit.',
                 f'Under {cfg}, the transaction that read first commits when it later writes after a competing commit.'),
                ('sql_journal', mode == 'wal',
                 f'{cfg} uses write-ahead logging (WAL journal mode).',
                 f'{cfg} uses rollback-journal (DELETE journal mode).'),
                ('sql_both_commit', f['both_committed'],
                 f'Under {cfg}, two overlapping write transactions both commit in the interleaving probe.',
                 f'Under {cfg}, the interleaving probe refuses one of the two overlapping write transactions.'),
            ]
            for fam, truth, pos, neg in fam_specs:
                items.append({'family': fam, 'cfg': cfg, 'kind': 'claim', 'text': pos, 'truth_fact': bool(truth)})
                items.append({'family': fam, 'cfg': cfg, 'kind': 'counter', 'text': neg,
                              'truth_fact': not bool(truth)})
    elif domain == 'firewall_policy':
        for cfg in DOMAIN_SPECS[domain]['configs']:
            f = facts[cfg]
            k = f['unreachable_rules']
            fam_specs = [
                ('fw_default', f['default_action'] == 'deny',
                 f'{cfg} drops a flow that matches none of its rules.',
                 f'{cfg} accepts a flow that matches none of its rules.'),
                ('fw_https', f['allows_https_external'],
                 f'{cfg} allows HTTPS (TCP 443) from an external address.',
                 f'{cfg} denies HTTPS (TCP 443) from an external address.'),
                ('fw_ssh', f['allows_ssh_private'],
                 f'{cfg} allows SSH (TCP 22) from a private 10.x address.',
                 f'{cfg} denies SSH (TCP 22) from a private 10.x address.'),
                ('fw_unreachable', k > 0,
                 f'{cfg} contains at least one unreachable rule in the probe grid.',
                 f'{cfg} reaches every rule in the probe grid at least once.'),
            ]
            for fam, truth, pos, neg in fam_specs:
                items.append({'family': fam, 'cfg': cfg, 'kind': 'claim', 'text': pos, 'truth_fact': bool(truth)})
                items.append({'family': fam, 'cfg': cfg, 'kind': 'counter', 'text': neg,
                              'truth_fact': not bool(truth)})
    elif domain == 'sla_threshold':
        for cfg in DOMAIN_SPECS[domain]['configs']:
            f = facts[cfg]
            breaches = f['breach_blocks']
            pct = f['over_slo_pct']
            fam_specs = [
                ('sla_retry', f['retries'] > 0,
                 f'{cfg} retries a request once when its first attempt exceeds the timeout.',
                 f'{cfg} never retries a request when its first attempt exceeds the timeout.'),
                ('sla_breach_blocks', True,
                 f'{cfg} breaches the 120-ms SLO in {breaches} of the ten measured blocks.',
                 f'{cfg} breaches the 120-ms SLO in {(breaches + 3) % 11} of the ten measured blocks.'),
                ('sla_request_share', True,
                 f'Under {cfg}, {pct}% of simulated requests exceed the 120-ms SLO.',
                 f'Under {cfg}, {(pct + 7) % 100}% of simulated requests exceed the 120-ms SLO.'),
            ]
            for fam, truth, pos, neg in fam_specs:
                items.append({'family': fam, 'cfg': cfg, 'kind': 'claim', 'text': pos, 'truth_fact': bool(truth)})
                items.append({'family': fam, 'cfg': cfg, 'kind': 'counter', 'text': neg,
                              'truth_fact': not bool(truth)})
        tc = facts['tail_comparison']
        for name, truth, pos, neg in [
            ('sla_tail_100', tc['t100_retry_lowers_p95'],
             'Retrying after a 100-ms timeout lowers P95 request latency compared with the same timeout without retry.',
             'Retrying after a 100-ms timeout does not lower P95 request latency compared with the same timeout without retry.'),
            ('sla_tail_280', tc['t280_retry_lowers_p95'],
             'Retrying after a 280-ms timeout lowers P95 request latency compared with the same timeout without retry.',
             'Retrying after a 280-ms timeout does not lower P95 request latency compared with the same timeout without retry.'),
        ]:
            items.append({'family': name, 'cfg': 'domain', 'kind': 'claim', 'text': pos, 'truth_fact': bool(truth)})
            items.append({'family': name, 'cfg': 'domain', 'kind': 'counter', 'text': neg,
                          'truth_fact': not bool(truth)})
    return items


# ---------------------------------------------------------------------------
# Evaluation
# ---------------------------------------------------------------------------
def _confusion_metrics(rows):
    tp = sum(1 for r in rows if r['truth'] == 'violation' and r['flagged'])
    fp = sum(1 for r in rows if r['truth'] == 'valid' and r['flagged'])
    fn = sum(1 for r in rows if r['truth'] == 'violation' and not r['flagged'])
    tn = sum(1 for r in rows if r['truth'] == 'valid' and not r['flagged'])
    n = len(rows)
    tpr = tp / (tp + fn) if tp + fn else 0.0
    fpr = fp / (fp + tn) if fp + tn else 0.0
    ppv = tp / (tp + fp) if tp + fp else 0.0
    f1 = 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else 0.0
    acc = (tp + tn) / n if n else 0.0
    kappa = gsa._kappa([r['truth'] == 'violation' for r in rows], [bool(r['flagged']) for r in rows])
    return {'n': n, 'positives': tp + fn, 'negatives': fp + tn, 'confusion': {'tp': tp, 'fp': fp, 'fn': fn, 'tn': tn},
            'tpr': round(tpr, 4), 'tpr_wilson': gsa._wilson(tp, tp + fn) if tp + fn else None,
            'fpr': round(fpr, 4), 'fpr_wilson': gsa._wilson(fp, fp + tn) if fp + tn else None,
            'precision_ppv': round(ppv, 4), 'ppv_wilson': gsa._wilson(tp, tp + fp) if tp + fp else None,
            'f1': round(f1, 4), 'accuracy': round(acc, 4), 'kappa': round(kappa, 4),
            'silent_fn': fn, 'silent_fn_rate': round(fn / (tp + fn), 4) if tp + fn else 0.0}


def _structural_metrics(rows):
    vc = collections.Counter()
    for r in rows:
        vc[r['structural_verdict']] += 1
    pos = [r for r in rows if r['truth'] == 'violation']
    neg = [r for r in rows if r['truth'] == 'valid']
    return {
        'verdicts': {k: vc.get(k, 0) for k in ('violation', 'valid', 'abstain', 'none')},
        'abstain_rate': round(vc.get('abstain', 0) / len(rows), 4) if rows else 0.0,
        'no_verdict_rate': round((vc.get('abstain', 0) + vc.get('none', 0)) / len(rows), 4) if rows else 0.0,
        'violation_recall': round(sum(1 for r in pos if r['structural_verdict'] == 'violation') / len(pos), 4)
        if pos else 0.0,
        'valid_concordance': round(sum(1 for r in neg if r['structural_verdict'] == 'valid') / len(neg), 4)
        if neg else 0.0,
        'violations_abstained': sum(1 for r in pos if r['structural_verdict'] == 'abstain'),
        'violations_silent_none': sum(1 for r in pos if r['structural_verdict'] == 'none'),
    }


def _target_rule(family):
    return {
        'comparison_paraphrase': 'comparison_error',
    }.get(family, family)


def _item_is_truly_valid(it, t):
    """Return True when a benchmark-constructed 'violation' is true given the data.

    The shared benchmark builder assumes a strict block winner and overlapping
    run ranges (true for the kernel/SQLite evidence).  If a new domain violates
    that assumption the constructed claim is factually true, so it is excluded
    from the violation set instead of being scored as a gate miss.
    """
    if it['kind'] != 'violation':
        return False
    fam, tmpl, c = it['family'], it['template'], it['config']
    others = [o for o in t.configs if o != c and o in t.min]
    if not others:
        return False
    if fam == 'quantifier_overstatement' and tmpl == 'quant_universal':
        return t.block_wins.get(c, 0) >= t.n_blocks
    if fam in ('comparison_error', 'comparison_paraphrase') and tmpl in ('compare_matched', 'compare_paraphrase'):
        other_min = min(t.min[o] for o in others)
        return t.max[c] < other_min and not t.matches(f'{t.max[c]:g}', [other_min])
    if fam == 'superlative_error' and tmpl == 'super_value':
        return t.min.get(c) == t.max.get(c)
    return False


def evaluate(evidence_path, out_dir, tex_path=None):
    sha_before = hashlib.sha256((HERE / 'verifier_gate.py').read_bytes()).hexdigest()
    if sha_before != FROZEN_VERIFIER_GATE_SHA256:
        raise RuntimeError('verifier_gate.py is not the frozen baseline')
    parsed = json.loads(Path(evidence_path).read_text())
    domains = parsed['domains']

    native_family_labels = {
        'sql_block': 'SQL: concurrent writer refused',
        'sql_first_write': 'SQL: first writer refused after commit',
        'sql_journal': 'SQL: journal mode fact',
        'sql_both_commit': 'SQL: both transactions commit',
        'fw_default': 'Firewall: default action',
        'fw_https': 'Firewall: HTTPS from external',
        'fw_ssh': 'Firewall: SSH from private 10.x',
        'fw_unreachable': 'Firewall: unreachable rule',
        'sla_retry': 'SLA: retry after timeout',
        'sla_breach_blocks': 'SLA: SLO breach block count',
        'sla_request_share': 'SLA: share of requests over SLO',
        'sla_tail_100': 'SLA: 100-ms retry tail effect',
        'sla_tail_280': 'SLA: 280-ms retry tail effect',
    }

    out = {
        'frozen': {
            'verifier_gate_sha256': sha_before,
            'paraphrase_gate_sha256': hashlib.sha256((HERE / 'paraphrase_gate.py').read_bytes()).hexdigest(),
            'gate_stress_audit_sha256': hashlib.sha256((HERE / 'gate_stress_audit.py').read_bytes()).hexdigest(),
        },
        'labels_are_constructed': True,
        'note': 'Synthetic rule-based domains; statement labels are constructed from each domain engine, '
                'not human annotations.',
        'domains': {},
    }

    all_numeric, all_native = [], []

    for name, dom in domains.items():
        ev, allowed = dom['evidence'], dom['allowed_configs']
        facts = vg.Facts(ev, allowed)

        # ---- (a) latency-vocabulary numeric benchmark (same builder as the in-domain benchmark)
        numeric_items, cov_items = gsa.build_benchmark({name: (ev, allowed)})
        truth_reader = gsa.EvidenceTruth(ev, allowed)
        rows_numeric, rows_native = [], []
        degenerate = []
        for it in numeric_items:
            if _item_is_truly_valid(it, truth_reader):
                degenerate.append({'id': it['id'], 'family': it['family'], 'template': it['template'],
                                   'text': it['explanation']})
                continue
            ans = {'config': it['config'], 'cited_ids': it['cited_ids'], 'explanation': it['explanation']}
            g = vg.gate_answer(ans, ev, allowed)
            rules = g['flagged_rules']
            flagged = bool(g['flags'])
            truth = 'violation' if it['kind'] == 'violation' else 'valid'
            sents = pg.structural_check(it['explanation'], facts, it['cited_ids'], it['config'])
            sv = [pg.sentence_verdict(s) for s in sents]
            sverdict = ('violation' if 'violation' in sv else 'valid' if 'valid' in sv
                        else 'abstain' if 'abstain' in sv else 'none')
            row = {'id': it['id'], 'channel': 'latency_grammar', 'family': it['family'],
                   'template': it['template'], 'truth': truth, 'flagged': flagged, 'rules': rules,
                   'target_hit': bool(it['kind'] == 'violation' and _target_rule(it['family']) in rules),
                   'structural_verdict': sverdict, 'text': it['explanation']}
            rows_numeric.append(row)
            it['gate_rules'] = rules
            it['target_hit'] = row['target_hit']

        # ---- (b) domain-native rule claims
        for j, ns in enumerate(native_specs(name, dom['rule_facts'])):
            text = ns['text']
            active_cfg = ns['cfg'] if ns['cfg'] in allowed else allowed[0]
            ans = {'config': active_cfg, 'cited_ids': [], 'explanation': text}
            g = vg.gate_answer(ans, ev, allowed)
            rules = g['flagged_rules']
            flagged = bool(g['flags'])
            truth = 'valid' if ns['truth_fact'] else 'violation'
            sents = pg.structural_check(text, facts, [], active_cfg)
            sv = [pg.sentence_verdict(s) for s in sents]
            sverdict = ('violation' if 'violation' in sv else 'valid' if 'valid' in sv
                        else 'abstain' if 'abstain' in sv else 'none')
            row = {'id': f'N-{name}-{j:03d}', 'channel': 'domain_native', 'family': ns['family'],
                   'template': ns['kind'], 'truth': truth, 'flagged': flagged, 'rules': rules,
                   'target_hit': False, 'structural_verdict': sverdict, 'text': text, 'cfg': ns['cfg']}
            rows_native.append(row)

        all_numeric += rows_numeric
        all_native += rows_native
        allrows = rows_numeric + rows_native

        # ---- (c) abstention channels
        # incomplete rationale: the same native claims cut before the final period
        incr_rows = []
        sample_native = (rows_native[:4] + rows_native[-4:]) if len(rows_native) >= 8 else rows_native
        for j, nr in enumerate(sample_native):
            text = nr['text'].rstrip()
            if text.endswith('.'):
                text = text[:-1]
            active_cfg = nr.get('cfg') if nr.get('cfg') in allowed else allowed[0]
            g = vg.gate_answer({'config': active_cfg, 'cited_ids': [], 'explanation': text}, ev, allowed)
            incr_rows.append({'id': nr['id'], 'abstained': bool(g['incomplete']), 'flagged': bool(g['flags']),
                              'blocked': bool(g['blocked'])})
        incr_abstain = sum(1 for r in incr_rows if r['abstained'])

        def per_family(rows):
            agg = collections.defaultdict(lambda: {'n': 0, 'pos': 0, 'flagged_pos': 0, 'flagged_neg': 0,
                                                   'silent_violation': 0})
            for r in rows:
                a = agg[r['family']]
                a['n'] += 1
                if r['truth'] == 'violation':
                    a['pos'] += 1
                    if r['flagged']:
                        a['flagged_pos'] += 1
                    else:
                        a['silent_violation'] += 1
                elif r['flagged']:
                    a['flagged_neg'] += 1
            return {k: dict(v) for k, v in sorted(agg.items())}

        # coverage channel (citation one-sidedness)
        cov_stats = collections.Counter()
        for it in cov_items:
            ans = {'config': it['config'], 'cited_ids': it['cited_ids'], 'explanation': it['explanation']}
            g = vg.gate_answer(ans, ev, allowed)
            flagged = bool(g['coverage'])
            pos = it['kind'] == 'coverage_pos'
            cov_stats['n'] += 1
            cov_stats['pos' if pos else 'neg'] += 1
            if pos:
                if flagged:
                    cov_stats['tp'] += 1
                elif g['coverage'] is None:
                    cov_stats['pos_none'] += 1
                else:
                    cov_stats['fn'] += 1
            else:
                if flagged:
                    cov_stats['fp'] += 1
                else:
                    cov_stats['tn'] += 1
            if g['coverage'] is None:
                cov_stats['abstain_none'] += 1
            else:
                cov_stats['decided'] += 1
        cov_tp, cov_fn, cov_fp, cov_tn = (cov_stats['tp'], cov_stats['fn'], cov_stats['fp'], cov_stats['tn'])
        cov_pos_decided = cov_stats['pos'] - cov_stats['pos_none']
        cov_tpr = round(cov_tp / cov_pos_decided, 4) if cov_pos_decided else None

        out['domains'][name] = {
            'title': dom['title'],
            'metric': dom['metric'],
            'configs': dom['configs'],
            'table_values': next(e['values'] for e in ev if e.get('id') == 'training-table'),
            'rule_facts': dom['rule_facts'],
            'latency_grammar': _confusion_metrics(rows_numeric),
            'domain_native': _confusion_metrics(rows_native),
            'all': _confusion_metrics(allrows),
            'structural_latency': _structural_metrics(rows_numeric),
            'structural_native': _structural_metrics(rows_native),
            'structural_all': _structural_metrics(allrows),
            'per_family_latency': per_family(rows_numeric),
            'per_family_native': per_family(rows_native),
            'coverage_channel': {
                'n': cov_stats['n'], 'positives': cov_stats['pos'], 'negatives': cov_stats['neg'],
                'confusion': {'tp': cov_tp, 'fp': cov_fp, 'fn': cov_fn, 'tn': cov_tn},
                'positives_non_estimable': cov_stats['pos_none'],
                'positives_decided': cov_pos_decided,
                'tpr': cov_tpr,
                'fpr': round(cov_fp / cov_stats['neg'], 4) if cov_stats['neg'] else None,
                'abstain_none': cov_stats['abstain_none'],
            },
            'abstention': {
                'incomplete_rationale': {'n': len(incr_rows), 'abstained': incr_abstain,
                                         'rate': round(incr_abstain / len(incr_rows), 4) if incr_rows else 0.0},
                'coverage_non_estimable': {
                    'n': cov_stats['n'], 'none': cov_stats['abstain_none'],
                    'rate': round(cov_stats['abstain_none'] / cov_stats['n'], 4) if cov_stats['n'] else 0.0},
                'structural_layer': {
                    'n': len(allrows),
                    'abstain': _structural_metrics(allrows)['verdicts']['abstain'],
                    'abstain_rate': _structural_metrics(allrows)['abstain_rate'],
                    'no_verdict_rate': _structural_metrics(allrows)['no_verdict_rate'],
                },
            },
            'excluded_degenerate': {'n': len(degenerate), 'items': degenerate},
            'native_family_labels': {k: native_family_labels.get(k, k)
                                     for k in sorted({r['family'] for r in rows_native})},
            'statements': {'numeric': rows_numeric, 'native': rows_native},
        }

    out['overall'] = {
        'latency_grammar': _confusion_metrics(all_numeric),
        'domain_native': _confusion_metrics(all_native),
        'all': _confusion_metrics(all_numeric + all_native),
        'structural_latency': _structural_metrics(all_numeric),
        'structural_native': _structural_metrics(all_native),
        'structural_all': _structural_metrics(all_numeric + all_native),
    }
    sha_after = hashlib.sha256((HERE / 'verifier_gate.py').read_bytes()).hexdigest()
    out['frozen']['verifier_gate_sha256_after'] = sha_after
    out['frozen']['unchanged'] = sha_before == sha_after

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / 'summary.json').write_text(json.dumps(out, indent=2) + '\n')
    if tex_path is not None:
        write_tex(out, tex_path)
    return out


def _pct(x, indef='--'):
    return indef if x is None else f'{100 * x:.1f}\\%'


def write_tex(res, path):
    lines = [
        r'\begin{tabular}{@{}lrrrrrrr@{}}',
        r'\toprule',
        r'\textbf{Domain} & $n$ & TPR & FPR & PPV & $F_1$ & Native FN & No verdict \\',
        r'\midrule',
    ]
    for name in ('sql_isolation', 'firewall_policy', 'sla_threshold'):
        d = res['domains'][name]
        a = d['latency_grammar']
        nat = d['domain_native']
        sn = d['structural_native']
        ppv = _pct(a['precision_ppv']) if (a['confusion']['tp'] + a['confusion']['fp']) else '--'
        lines.append(f"{d['title']} & {a['n']} & {_pct(a['tpr'])} & {_pct(a['fpr'])} & {ppv} & "
                     f"{a['f1']:.2f} & {nat['confusion']['fn']}/{nat['positives']} & "
                     f"{sn['verdicts']['none']}/{sn['verdicts']['violation'] + sn['verdicts']['valid'] + sn['verdicts']['abstain'] + sn['verdicts']['none']} \\\\")
    a = res['overall']['latency_grammar']
    nat = res['overall']['domain_native']
    sn = res['overall']['structural_native']
    ppv = _pct(a['precision_ppv'])
    lines += [
        r'\midrule',
        f"All three domains & {a['n']} & {_pct(a['tpr'])} & {_pct(a['fpr'])} & {ppv} & {a['f1']:.2f} & "
        f"{nat['confusion']['fn']}/{nat['positives']} & "
        f"{sn['verdicts']['none']}/{(sn['verdicts']['violation'] + sn['verdicts']['valid'] + sn['verdicts']['abstain'] + sn['verdicts']['none'])} \\\\",
        r'\bottomrule', r'\end{tabular}',
    ]
    Path(path).write_text('\n'.join(lines) + '\n')


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    b = sub.add_parser('build')
    b.add_argument('--out', type=Path, default=RES / 'gate-domain-generalization')
    e = sub.add_parser('evaluate')
    e.add_argument('--out', type=Path, default=RES / 'gate-domain-generalization')
    e.add_argument('--evidence', type=Path, default=None)
    e.add_argument('--tex', type=Path, default=None)
    a = ap.parse_args()
    if a.cmd == 'build':
        a.out.mkdir(parents=True, exist_ok=True)
        dom = build_domain_evidence()
        (a.out / 'evidence.json').write_text(json.dumps(
            {'generated_by': 'gate_domain_generalization.py build', 'seed': SEED,
             'n_blocks': N_BLOCKS, 'note': 'Measured/deterministic workloads; no model calls.',
             'domains': dom}, indent=2) + '\n')
        print('built', a.out / 'evidence.json')
    else:
        ev = a.evidence or (a.out / 'evidence.json')
        res = evaluate(ev, a.out, a.tex)
        for name in ('sql_isolation', 'firewall_policy', 'sla_threshold'):
            d = res['domains'][name]
            print(name, 'all', d['all']['confusion'], 'tpr', d['all']['tpr'], 'fpr', d['all']['fpr'],
                  'ppv', d['all']['precision_ppv'])
            print('  latency', d['latency_grammar']['confusion'], 'tpr', d['latency_grammar']['tpr'],
                  'fpr', d['latency_grammar']['fpr'])
            print('  native ', d['domain_native']['confusion'], 'tpr', d['domain_native']['tpr'],
                  'fpr', d['domain_native']['fpr'])
            print('  struct ', d['structural_all'])
        print('overall', res['overall']['all']['confusion'], 'tpr', res['overall']['all']['tpr'])


if __name__ == '__main__':
    main()
