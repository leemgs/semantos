#!/usr/bin/env python3
"""Fresh SQLite commit-latency measurements on the second host (R6).

The protocol is the one of domain_sqlite.py (four configurations crossing
SQLite `synchronous` NORMAL/OFF with journal mode DELETE/WAL; objective P95
commit latency; fresh child process and fresh database file per run; WARMUP
warm-up then TRANSACTIONS measured write transactions; configurations
randomized within each block with a fixed seed; readback confirms the
setting).  It runs on the second host of the R6 pre-registration (this
container), so every block is a new host measurement and none of the original
host's runs is reused.

Three subcommands:

* ``session``   one measurement session with named roles and block counts
                (e.g. ``--roles train:10,retrieval:10,test:20``), rows per
                commit ``--rows`` (10 = the domain_sqlite workload W10, 100 =
                the new workload family W100);
* ``templates`` the R6-reliance evidence family: ``--templates 84``
                independent measurement sessions, each with
                ``--train-groups 4`` groups of ``--blocks-per-group 5``
                training blocks and ``--retrieval 10`` retrieval blocks;
                resumable, stops cleanly after ``--max-seconds``;
* ``build``     assembles the evidence items of every template from
                runs.jsonl (four table items, four graph items, forty
                retrieval items) into templates.jsonl and plan.json;
* ``child``     internal: one run in a fresh process.

    python3 r6_sqlite_measure.py session --out results/r6-conflict-h2-explore/w10 --roles train:10,retrieval:10,test:20 --rows 10
    python3 r6_sqlite_measure.py templates --out results/r6-reliance-family --templates 84 --max-seconds 240
    python3 r6_sqlite_measure.py build --out results/r6-reliance-family
"""
import argparse
import hashlib
import json
import math
import os
import platform
import random
import sqlite3
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from r6_common import CONFIGS, SEED  # noqa: E402

WARMUP, TXNS, PAYLOAD = 10, 200, 100


def p95_us(lat_ns):
    v = sorted(x / 1000 for x in lat_ns)
    return round(v[math.ceil(.95 * len(v)) - 1], 3)


def child(sync, journal, rows, payload_bytes, warmup, txns, workdir):
    """One run: fresh database file, warmup + txns write transactions; prints latencies in ns."""
    rows, payload_bytes, warmup, txns = int(rows), int(payload_bytes), int(warmup), int(txns)
    path = os.path.join(workdir, 'bench.db')
    con = sqlite3.connect(path, isolation_level=None)
    con.execute(f'PRAGMA journal_mode={journal}')
    con.execute(f'PRAGMA synchronous={sync}')
    con.execute('CREATE TABLE t (id INTEGER PRIMARY KEY, payload BLOB)')
    payload = os.urandom(payload_bytes)
    lat = []
    for i in range(warmup + txns):
        t0 = time.perf_counter_ns()
        con.execute('BEGIN')
        con.executemany('INSERT INTO t (payload) VALUES (?)', [(payload,)] * rows)
        con.execute('COMMIT')
        if i >= warmup:
            lat.append(time.perf_counter_ns() - t0)
    readback = (con.execute('PRAGMA journal_mode').fetchone()[0], con.execute('PRAGMA synchronous').fetchone()[0])
    con.close()
    print(json.dumps({'lat_ns': lat, 'readback': readback}))


def host_info():
    cpu = ''
    try:
        text = Path('/proc/cpuinfo').read_text()
        if 'model name' in text:
            cpu = text.split('model name', 1)[1].split('\n')[0].split(':', 1)[-1].strip()
    except OSError:
        pass
    return {'platform': platform.platform(), 'kernel': platform.release(), 'python': platform.python_version(),
            'cpuinfo_model_name': cpu, 'cpu_count': os.cpu_count(),
            'sqlite_version': sqlite3.sqlite_version}


def run_one(name, rows, warmup, txns, payload, workdir):
    sync, journal = CONFIGS[name]
    with tempfile.TemporaryDirectory(dir=workdir) as wd:
        t0 = time.time_ns()
        out = subprocess.run([sys.executable, __file__, 'child', sync, journal, str(rows), str(payload),
                              str(warmup), str(txns), wd], capture_output=True, text=True, check=True).stdout
    r = json.loads(out)
    return {'sync': sync, 'journal': journal, 'readback': r['readback'],
            'p95_us': p95_us(r['lat_ns']), 'started_utc_ns': t0}


def session(args):
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    if (out / 'runs.jsonl').exists():
        raise SystemExit('runs.jsonl exists; a session is measured once')
    roles = []
    for p in args.roles.split(','):
        role, n = p.split(':')
        roles.append((role, int(n)))
    rng = random.Random(args.seed)
    plan = {'protocol': 'R6 fresh SQLite session on the second host (same protocol as domain_sqlite.py)',
            'configs': CONFIGS, 'roles': roles, 'warmup': args.warmup, 'transactions': args.txns,
            'rows_per_transaction': args.rows, 'payload_bytes': args.payload, 'seed': args.seed,
            'objective': 'P95 commit latency, us', 'source_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'host': host_info(), 'written_utc_ns': time.time_ns()}
    (out / 'plan.json').write_text(json.dumps(plan, indent=1) + '\n')
    schedule = []
    for role, blocks in roles:
        for b in range(blocks):
            names = list(CONFIGS)
            rng.shuffle(names)
            schedule += [(role, b, n) for n in names]
    with (out / 'runs.jsonl').open('w') as fh:
        for role, b, name in schedule:
            r = run_one(name, args.rows, args.warmup, args.txns, args.payload, args.workdir)
            row = {'id': f'{role}-{b}-{name}', 'role': role, 'block': b, 'name': name,
                   'rows_per_transaction': args.rows, 'transactions': args.txns, 'warmup': args.warmup, **r}
            fh.write(json.dumps(row) + '\n')
            print(row['id'], row['p95_us'], row['readback'], flush=True)
    digest = {n: hashlib.sha256((out / n).read_bytes()).hexdigest() for n in ('plan.json', 'runs.jsonl')}
    (out / 'SHA256SUMS.json').write_text(json.dumps(digest, indent=1) + '\n')


def rows_per_template(train_groups, blocks_per_group, retrieval):
    return (train_groups * blocks_per_group + retrieval) * len(CONFIGS)


def templates(args):
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    plan_path = out / 'plan.json'
    per = rows_per_template(args.train_groups, args.blocks_per_group, args.retrieval)
    if not plan_path.exists():
        plan = {'protocol': 'R6-reliance evidence family: independent fresh SQLite measurement templates on the second host',
                'templates': args.templates, 'train_groups': args.train_groups,
                'blocks_per_group': args.blocks_per_group, 'retrieval_blocks': args.retrieval,
                'warmup': args.warmup, 'transactions': args.txns, 'rows_per_transaction': args.rows,
                'payload_bytes': args.payload, 'seed': args.seed, 'configs': CONFIGS,
                'rows_per_template': per,
                'schedule': 'within each block the four configs are shuffled by random.Random(seed + template); '
                            'training blocks use the block index g*blocks_per_group + b, retrieval blocks 0..retrieval-1',
                'source_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                'host': host_info(), 'written_utc_ns': time.time_ns()}
        plan_path.write_text(json.dumps(plan, indent=1) + '\n')
    else:
        plan = json.loads(plan_path.read_text())
    runs_path = out / 'runs.jsonl'
    counts = {}
    if runs_path.exists():
        for line in runs_path.read_text().splitlines():
            if line.strip():
                t = json.loads(line)['template']
                counts[t] = counts.get(t, 0) + 1
    done = {t for t, c in counts.items() if c == per}
    started = time.monotonic()
    wrote = 0
    for t in range(args.templates):
        if t in done:
            continue
        if time.monotonic() - started > args.max_seconds:
            break
        rng = random.Random(args.seed + t)
        rows = []
        # training blocks: group g, local block b  -> global train block index g*blocks_per_group + b
        for g in range(args.train_groups):
            for b in range(args.blocks_per_group):
                block = g * args.blocks_per_group + b
                names = list(CONFIGS)
                rng.shuffle(names)
                for name in names:
                    r = run_one(name, args.rows, args.warmup, args.txns, args.payload, args.workdir)
                    rows.append({'id': f't{t:02d}-train-{block}-{name}', 'template': t, 'role': 'train', 'group': g,
                                 'block': block, 'name': name, 'rows_per_transaction': args.rows,
                                 'transactions': args.txns, 'warmup': args.warmup, **r})
        for block in range(args.retrieval):
            names = list(CONFIGS)
            rng.shuffle(names)
            for name in names:
                r = run_one(name, args.rows, args.warmup, args.txns, args.payload, args.workdir)
                rows.append({'id': f't{t:02d}-retrieval-{block}-{name}', 'template': t, 'role': 'retrieval',
                             'group': None, 'block': block, 'name': name, 'rows_per_transaction': args.rows,
                             'transactions': args.txns, 'warmup': args.warmup, **r})
        with runs_path.open('a') as fh:
            for row in rows:
                fh.write(json.dumps(row) + '\n')
        wrote += 1
        print(f'template {t} complete ({len(rows)} runs); elapsed {time.monotonic()-started:.1f}s', flush=True)
    n_done = len(done) + wrote
    print(f'{n_done} of {args.templates} templates complete; wrote {wrote} this invocation')


def table_and_graph(items_runs, train_groups, blocks_per_group):
    """Evidence items of one template from its measured rows."""
    items = []
    for g in range(train_groups):
        vals = {}
        for name in CONFIGS:
            v = [r['p95_us'] for r in items_runs if r['role'] == 'train' and r['group'] == g and r['name'] == name]
            vals[name] = round(statistics.mean(v), 3)
        items.append({'id': f'table-g{g}', 'kind': 'table', 'values': vals})
        # saturated two-factor contrast of the 2x2 (synchronous x journal) table:
        # baseline = sync_normal_delete, a = sync_normal_wal, b = sync_off_delete, joint = sync_off_wal
        base, a, b, joint = (vals['sync_normal_delete'], vals['sync_normal_wal'],
                             vals['sync_off_delete'], vals['sync_off_wal'])
        items.append({'id': f'interaction-g{g}', 'kind': 'graph', 'contrast_us': round(joint - a - b + base, 3),
                      'edges': [], 'scope': 'same measured training table (group %d); reparameterization, not extra evidence' % g})
    for r in items_runs:
        if r['role'] == 'retrieval':
            items.append({'id': f"retrieval-{r['block']}-{r['name']}", 'kind': 'retrieval', 'config': r['name'],
                          'block': r['block'], 'transactions': r['transactions'], 'p95_us': r['p95_us']})
    return items


def build(args):
    out = args.out
    plan = json.loads((out / 'plan.json').read_text())
    rows = [json.loads(x) for x in (out / 'runs.jsonl').read_text().splitlines() if x.strip()]
    by = {}
    for r in rows:
        by.setdefault(r['template'], []).append(r)
    n_items = 4 + 4 + 40
    lines = []
    for t in sorted(by):
        items = table_and_graph(by[t], plan['train_groups'], plan['blocks_per_group'])
        assert len(items) == n_items, (t, len(items))
        lines.append(json.dumps({'template': t, 'items': items}))
    (out / 'templates.jsonl').write_text('\n'.join(lines) + '\n')
    plan.update(built_utc_ns=time.time_ns(), items_per_template={'table': 4, 'graph': 4, 'retrieval': 40},
                evidence_items=len(lines))
    (out / 'plan.json').write_text(json.dumps(plan, indent=1) + '\n')
    digest = {n: hashlib.sha256((out / n).read_bytes()).hexdigest() for n in ('plan.json', 'runs.jsonl', 'templates.jsonl')}
    (out / 'SHA256SUMS.json').write_text(json.dumps(digest, indent=1) + '\n')
    print(f'built {len(lines)} templates from {len(rows)} runs')


def main():
    if len(sys.argv) > 1 and sys.argv[1] == 'child':
        return child(*sys.argv[2:9])
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('session')
    s.add_argument('--out', type=Path, required=True)
    s.add_argument('--roles', default='train:10,retrieval:10,test:20')
    s.add_argument('--rows', type=int, default=10)
    s.add_argument('--seed', type=int, default=SEED)
    s.add_argument('--warmup', type=int, default=WARMUP)
    s.add_argument('--txns', type=int, default=TXNS)
    s.add_argument('--payload', type=int, default=PAYLOAD)
    s.add_argument('--workdir', default=None)
    t = sub.add_parser('templates')
    t.add_argument('--out', type=Path, required=True)
    t.add_argument('--templates', type=int, default=84)
    t.add_argument('--train-groups', type=int, default=4)
    t.add_argument('--blocks-per-group', type=int, default=5)
    t.add_argument('--retrieval', type=int, default=10)
    t.add_argument('--rows', type=int, default=10)
    t.add_argument('--seed', type=int, default=SEED)
    t.add_argument('--warmup', type=int, default=WARMUP)
    t.add_argument('--txns', type=int, default=TXNS)
    t.add_argument('--payload', type=int, default=PAYLOAD)
    t.add_argument('--max-seconds', type=float, default=240.0)
    t.add_argument('--workdir', default=None)
    b = sub.add_parser('build')
    b.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    {'session': session, 'templates': templates, 'build': build}[a.cmd](a)


if __name__ == '__main__':
    main()
