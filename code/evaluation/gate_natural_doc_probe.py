#!/usr/bin/env python3
"""Boundary probe of the frozen deterministic verifier gate on natural official documentation.

The literal claim-to-evidence gate (``verifier_gate.py``) and the structural
claim-graph layer (``paraphrase_gate.py``) were written for a four-configuration
latency-advice task.  ``gate_domain_generalization.py`` showed that the frozen
numeric grammar transfers to three *rule-based* domains whose evidence is
supplied in the same machine-readable schema.  This probe asks the prior
question for natural prose: what does the same frozen code do when the
evidence is a short excerpt of public official documentation and the statement
is an ordinary documented fact?

Twenty excerpt pairs are taken from four public official documentation sets
(PostgreSQL 17, SQLite, Git, systemd; each excerpt <= 300 words, quoted
verbatim from the pages fetched on 2026-12-29, ``kind: doc``):

* four numeric pairs per document: the true claim restates a documented value
  or default, and the false claim is a deterministic single edit of it (value
  change, unit change, or bounds reversal);
* one domain-native rule pair per document: the true claim restates a
  documented rule and the false claim reverses it.

Each pair yields 20 claims per document (8 numeric + 2 native), 40 claims in
all (20 true, 20 false).  Every label is fixed by construction from the
documentation text; no human annotator, AI annotator or model call is
involved.  Each claim is passed to the frozen ``vg.run_checks`` (with a
``Facts`` built from the excerpt as ``kind: doc``) and to
``pg.structural_check``; the confusion and structural metrics reuse
``gate_domain_generalization._confusion_metrics`` and
``._structural_metrics``.  The frozen gate files are only imported and their
SHA-256 is checked before and after evaluation.

This is a *boundary demonstration*, not a generalization success: a
non-zero detection rate on these out-of-grammar claims is reported as
measured, and a silent pass is reported as a silent pass.

Outputs: ``results/gate-natural-doc-probe/items.json`` and ``summary.json``,
``paper/gate-natural-doc.tex`` (the summarising table).

    python3 gate_natural_doc_probe.py build --out results/gate-natural-doc-probe
    python3 gate_natural_doc_probe.py evaluate --out results/gate-natural-doc-probe \
        --tex ../../paper/gate-natural-doc.tex
"""
import argparse
import collections
import hashlib
import json
import re
from pathlib import Path

import verifier_gate as vg          # frozen literal gate (hash checked below)
import paraphrase_gate as pg        # frozen structural layer
import gate_domain_generalization as gdg

HERE = Path(__file__).resolve().parent
RES = HERE / 'results'
PAPER = HERE.parent.parent / 'paper'
FROZEN_VERIFIER_GATE_SHA256 = 'effa9baed9b4b83504eedc2f5989caa2fceab5879a672648bedb334e010bda6d'
FROZEN_PARAPHRASE_GATE_SHA256 = '81693330fd4e1d2ac88f921b9d0963c4774a5a73881db9d3aa8a9043172d4f65'
RETRIEVED = '2026-12-29'

DOCUMENTS = {
    'postgresql': {
        'title': 'PostgreSQL 17 documentation',
        'license': 'PostgreSQL License (permissive)',
        'url': 'https://www.postgresql.org/docs/17/',
    },
    'sqlite': {
        'title': 'SQLite documentation',
        'license': 'Public domain',
        'url': 'https://www.sqlite.org/docs.html',
    },
    'git': {
        'title': 'Git documentation',
        'license': 'GPL-2.0 (documentation included; short quotations with attribution)',
        'url': 'https://git-scm.com/docs',
    },
    'systemd': {
        'title': 'systemd manual pages',
        'license': 'LGPL-2.1',
        'url': 'https://www.freedesktop.org/software/systemd/man/latest/',
    },
}

# Verbatim excerpts (whitespace-normalised) from the official pages fetched on
# RETRIEVED; each is <= 300 words.  The SHA-256 of each text is recorded in
# items.json as excerpt_sha256 and is what every claim row refers to.
EXCERPTS = {
    "pg_maxconn": "max_connections ( integer ) # Determines the maximum number of concurrent connections to the database server. The default is typically 100 connections, but might be less if your kernel settings will not support it (as determined during initdb ). This parameter can only be set at server start.",
    "pg_sync": "synchronous_commit ( enum ) # Specifies how much WAL processing must complete before the database server returns a “ success ” indication to the client. Valid values are remote_apply , on (the default), remote_write , local , and off . If synchronous_standby_names is empty, the only meaningful settings are on and off ; remote_apply , remote_write and local all provide the same local synchronization level as on . The local behavior of all non- off modes is to wait for local flush of WAL to disk. In off mode, there is no waiting, so there can be a delay between when success is reported to the client and when the transaction is later guaranteed to be safe against a server crash. (The maximum delay is three times wal_writer_delay .)",
    "pg_workmem": "work_mem ( integer ) # Sets the base maximum amount of memory to be used by a query operation (such as a sort or hash table) before writing to temporary disk files. If this value is specified without units, it is taken as kilobytes. The default value is four megabytes ( 4MB ). Note that a complex query might perform several sort and hash operations at the same time, with each operation generally being allowed to use as much memory as this value specifies before it starts to write data into temporary files.",
    "pg_stmttimeout": "statement_timeout ( integer ) # Abort any statement that takes more than the specified amount of time. If log_min_error_statement is set to ERROR or lower, the statement that timed out will also be logged. If this value is specified without units, it is taken as milliseconds. A value of zero (the default) disables the timeout.",
    "pg_sync_sem": "If synchronous_standby_names is empty, the only meaningful settings are on and off ; remote_apply , remote_write and local all provide the same local synchronization level as on . The local behavior of all non- off modes is to wait for local flush of WAL to disk. In off mode, there is no waiting, so there can be a delay between when success is reported to the client and when the transaction is later guaranteed to be safe against a server crash.",
    "sq_sync": "PRAGMA synchronous PRAGMA schema. synchronous; PRAGMA schema. synchronous = 0 | OFF | 1 | NORMAL | 2 | FULL | 3 | EXTRA ; Query or change the setting of the \"synchronous\" flag. The first (query) form will return the synchronous setting as an integer. The second form changes the synchronous setting. The meanings of the various synchronous settings are as follows: EXTRA (3) EXTRA synchronous is like FULL with the addition that the directory containing a rollback journal is synced after that journal is unlinked to commit a transaction in DELETE mode. EXTRA provides additional durability if the commit is followed closely by a power loss. Without EXTRA, depending on the underlying filesystem, it is possible that a single transaction that commits right before a power loss might get rolled back upon reboot. The database will not go corrupt. But the last transaction might go missing, thus violating durability, if EXTRA is not set. EXTRA is no different from FULL in WAL mode . FULL (2) When synchronous is FULL (2), the SQLite database engine will use the xSync method of the VFS to ensure that all content is safely written to the disk surface prior to continuing. This ensures that an operating system crash or power failure will not corrupt the database. FULL is the default synchronous mode for a rollback journal .",
    "sq_autockpt": "PRAGMA wal_autocheckpoint PRAGMA wal_autocheckpoint; PRAGMA wal_autocheckpoint= N ; This pragma queries or sets the write-ahead log auto-checkpoint interval. When the write-ahead log is enabled (via the journal_mode pragma ) a checkpoint will be run automatically whenever the write-ahead log equals or exceeds N pages in length. Setting the auto-checkpoint size to zero or a negative value turns auto-checkpointing off. This pragma is a wrapper around the sqlite3_wal_autocheckpoint() C interface. All automatic checkpoints are PASSIVE . Autocheckpointing is enabled by default with an interval of 1000 or SQLITE_DEFAULT_WAL_AUTOCHECKPOINT .",
    "sq_cache": "PRAGMA cache_size PRAGMA schema. cache_size; PRAGMA schema. cache_size = pages ; PRAGMA schema. cache_size = - kibibytes ; Query or change the suggested maximum number of database disk pages that SQLite will hold in memory at once per open database file. Whether or not this suggestion is honored is at the discretion of the Application Defined Page Cache . The default page cache that is built into SQLite honors the request, however alternative application-defined page cache implementations may choose to interpret the suggested cache size in different ways or to ignore it altogether. The default suggested cache size is -2000, which means the cache size is limited to 2048000 bytes of memory.",
    "sq_busy": "PRAGMA busy_timeout PRAGMA busy_timeout; PRAGMA busy_timeout = milliseconds ; Query or change the setting of the busy timeout . This pragma is an alternative to the sqlite3_busy_timeout() C-language interface which is made available as a pragma for use with language bindings that do not provide direct access to sqlite3_busy_timeout() . Each database connection can only have a single busy handler . This PRAGMA sets the busy handler for the process, possibly overwriting any previously set busy handler. The maximum timeout is 2147483647 milliseconds (about 24.9 days).",
    "sq_wal_native": "WAL provides more concurrency as readers do not block writers and a writer does not block readers. Reading and writing can proceed concurrently.",
    "git_gcauto": "gc.auto When there are approximately more than this many loose objects in the repository, git gc --auto will pack them. Some Porcelain commands use this command to perform a light-weight garbage collection from time to time. The default value is 6700.",
    "git_prune": "gc.pruneExpire When git gc is run, it will call prune --expire 2.weeks.ago (and repack --cruft --cruft-expiration 2.weeks.ago if using cruft packs via gc.cruftPacks or --cruft ).",
    "git_postbuf": "http.postBuffer Maximum size in bytes of the buffer used by smart HTTP transports when POSTing data to the remote system. For requests larger than this buffer size, HTTP/1.1 and Transfer-Encoding: chunked is used to avoid creating a massive pack file locally. Default is 1 MiB, which is sufficient for most requests.",
    "git_maxinput": "receive.maxInputSize If the size of the incoming pack stream is larger than this limit, then git-receive-pack will error out, instead of accepting the pack file. If not set or set to 0, then the size is unlimited.",
    "git_autocrlf": "core.autocrlf Setting this variable to \"true\" is the same as setting the text attribute to \"auto\" on all files and core.eol to \"crlf\". Set to true if you want to have CRLF line endings in your working directory and the repository has LF line endings. This variable can be set to input , in which case no output conversion is performed.",
    "sd_defstop": "DefaultTimeoutStopSec= , DefaultTimeoutAbortSec= , DefaultRestartSec= ¶ Configures the default timeouts for starting, stopping and aborting of units, as well as the default time to sleep between automatic restarts of units, as configured per-unit in TimeoutStartSec= , TimeoutStopSec= , TimeoutAbortSec= and RestartSec= (for services, see systemd.service (5) for details on the per-unit settings). For non-service units, DefaultTimeoutStartSec= sets the default TimeoutSec= value. DefaultTimeoutStartSec= and DefaultTimeoutStopSec= default to 90 s in the system manager and 90 s in the user manager. DefaultTimeoutAbortSec= is not set by default so that all units fall back to TimeoutStopSec= . DefaultRestartSec= defaults to 100 ms.",
    "sd_restartsec": "RestartSec= ¶ Configures the time to sleep before restarting a service (as configured with Restart= ). Takes a unit-less value in seconds, or a time span value such as \"5min 20s\". Defaults to 100ms.",
    "sd_startlimit": "DefaultStartLimitIntervalSec= , DefaultStartLimitBurst= ¶ Configure the default unit start rate limiting, as configured per-service by StartLimitIntervalSec= and StartLimitBurst= . See systemd.service (5) for details on the per-service settings. DefaultStartLimitIntervalSec= defaults to 10s. DefaultStartLimitBurst= defaults to 5.",
    "sd_runtimemax": "RuntimeMaxSec= ¶ Configures a maximum time for the service to run. If this is used and the service has been active for longer than the specified time it is terminated and put into a failure state. Note that this setting does not have any effect on Type=oneshot services, as they terminate immediately after activation completed (use TimeoutStartSec= to limit their activation). Pass \" infinity \" (the default) to configure no runtime limit.",
    "sd_restart_native": "If set to on-success , it will be restarted only when the service process exits cleanly. In this context, a clean exit means any of the following: exit code of 0;"
}

LOCATORS = {
    'pg_maxconn': ('postgresql', 'runtime-config-connection.html#GUC-MAX-CONNECTIONS',
                   'https://www.postgresql.org/docs/17/runtime-config-connection.html'),
    'pg_sync': ('postgresql', 'runtime-config-wal.html#GUC-SYNCHRONOUS-COMMIT',
                'https://www.postgresql.org/docs/17/runtime-config-wal.html'),
    'pg_workmem': ('postgresql', 'runtime-config-resource.html#GUC-WORK-MEM',
                   'https://www.postgresql.org/docs/17/runtime-config-resource.html'),
    'pg_stmttimeout': ('postgresql', 'runtime-config-client.html#GUC-STATEMENT-TIMEOUT',
                       'https://www.postgresql.org/docs/17/runtime-config-client.html'),
    'pg_sync_sem': ('postgresql', 'runtime-config-wal.html#GUC-SYNCHRONOUS-COMMIT',
                    'https://www.postgresql.org/docs/17/runtime-config-wal.html'),
    'sq_sync': ('sqlite', 'pragma.html#pragma_synchronous', 'https://www.sqlite.org/pragma.html'),
    'sq_autockpt': ('sqlite', 'pragma.html#pragma_wal_autocheckpoint',
                    'https://www.sqlite.org/pragma.html'),
    'sq_cache': ('sqlite', 'pragma.html#pragma_cache_size', 'https://www.sqlite.org/pragma.html'),
    'sq_busy': ('sqlite', 'pragma.html#pragma_busy_timeout', 'https://www.sqlite.org/pragma.html'),
    'sq_wal_native': ('sqlite', 'wal.html section 1 Overview', 'https://www.sqlite.org/wal.html'),
    'git_gcauto': ('git', 'git-config.html#Documentation/git-config.txt-gc.auto',
                   'https://git-scm.com/docs/git-config'),
    'git_prune': ('git', 'git-config.html#Documentation/git-config.txt-gc.pruneExpire',
                  'https://git-scm.com/docs/git-config'),
    'git_postbuf': ('git', 'git-config.html#Documentation/git-config.txt-httppostBuffer',
                    'https://git-scm.com/docs/git-config'),
    'git_maxinput': ('git', 'git-config.html#Documentation/git-config.txt-receivemaxInputSize',
                     'https://git-scm.com/docs/git-config'),
    'git_autocrlf': ('git', 'git-config.html#Documentation/git-config.txt-coreautocrlf',
                     'https://git-scm.com/docs/git-config'),
    'sd_defstop': ('systemd', 'systemd-system.conf.html DefaultTimeoutStopSec=',
                   'https://www.freedesktop.org/software/systemd/man/latest/systemd-system.conf.html'),
    'sd_restartsec': ('systemd', 'systemd.service.html RestartSec=',
                      'https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html'),
    'sd_startlimit': ('systemd', 'systemd-system.conf.html DefaultStartLimitBurst=',
                      'https://www.freedesktop.org/software/systemd/man/latest/systemd-system.conf.html'),
    'sd_runtimemax': ('systemd', 'systemd.service.html RuntimeMaxSec=',
                      'https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html'),
    'sd_restart_native': ('systemd', 'systemd.service.html Restart=',
                          'https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html'),
}

# (pair_id, doc, excerpt_id, channel, edit_family, true claim, false claim)
PAIRS = [
    ('PG-1', 'postgresql', 'pg_maxconn', 'numeric', 'wrong_value',
     'max_connections determines the maximum number of concurrent connections to the database server; the default is typically 100 connections.',
     'max_connections determines the maximum number of concurrent connections to the database server; the default is typically 500 connections.'),
    ('PG-2', 'postgresql', 'pg_sync', 'numeric', 'wrong_value',
     'With synchronous_commit, the maximum delay between when success is reported to the client and when the transaction is later guaranteed to be safe against a server crash is three times wal_writer_delay.',
     'With synchronous_commit, the maximum delay between when success is reported to the client and when the transaction is later guaranteed to be safe against a server crash is ten times wal_writer_delay.'),
    ('PG-3', 'postgresql', 'pg_workmem', 'numeric', 'wrong_unit',
     'The default value of work_mem is four megabytes (4MB).',
     'The default value of work_mem is four gigabytes (4GB).'),
    ('PG-4', 'postgresql', 'pg_stmttimeout', 'numeric', 'wrong_unit',
     'For statement_timeout, if the value is specified without units, it is taken as milliseconds, and a value of zero (the default) disables the timeout.',
     'For statement_timeout, if the value is specified without units, it is taken as seconds, and a value of zero (the default) disables the timeout.'),
    ('PG-5', 'postgresql', 'pg_sync_sem', 'native', 'semantic_reversal',
     'If synchronous_standby_names is empty, the only meaningful synchronous_commit settings are on and off; in off mode there is no waiting, so there can be a delay between when success is reported to the client and when the transaction is later guaranteed to be safe against a server crash.',
     'If synchronous_standby_names is empty, the only meaningful synchronous_commit settings are on and off; in off mode the server waits for the local flush of WAL to disk before reporting success to the client.'),
    ('SQ-1', 'sqlite', 'sq_sync', 'numeric', 'wrong_value',
     'FULL is the default synchronous mode for a rollback journal.',
     'NORMAL is the default synchronous mode for a rollback journal.'),
    ('SQ-2', 'sqlite', 'sq_autockpt', 'numeric', 'wrong_value',
     'Autocheckpointing is enabled by default with an interval of 1000 or SQLITE_DEFAULT_WAL_AUTOCHECKPOINT.',
     'Autocheckpointing is enabled by default with an interval of 100 or SQLITE_DEFAULT_WAL_AUTOCHECKPOINT.'),
    ('SQ-3', 'sqlite', 'sq_cache', 'numeric', 'wrong_value',
     'The default suggested cache size is -2000, which means the cache size is limited to 2048000 bytes of memory.',
     'The default suggested cache size is -2000, which means the cache size is limited to 20480000 bytes of memory.'),
    ('SQ-4', 'sqlite', 'sq_busy', 'numeric', 'wrong_unit',
     'The maximum busy_timeout is 2147483647 milliseconds (about 24.9 days).',
     'The maximum busy_timeout is 2147483647 seconds (about 24.9 days).'),
    ('SQ-5', 'sqlite', 'sq_wal_native', 'native', 'semantic_reversal',
     'WAL provides more concurrency as readers do not block writers and a writer does not block readers; reading and writing can proceed concurrently.',
     'WAL provides more concurrency because readers block writers and a writer blocks readers; reading and writing cannot proceed concurrently.'),
    ('GT-1', 'git', 'git_gcauto', 'numeric', 'wrong_value',
     'For gc.auto, the default value is 6700 loose objects.',
     'For gc.auto, the default value is 670 loose objects.'),
    ('GT-2', 'git', 'git_prune', 'numeric', 'wrong_value',
     'When git gc is run, it will call prune --expire 2.weeks.ago.',
     'When git gc is run, it will call prune --expire 2.days.ago.'),
    ('GT-3', 'git', 'git_postbuf', 'numeric', 'wrong_unit',
     'The default value of http.postBuffer is 1 MiB.',
     'The default value of http.postBuffer is 1 GiB.'),
    ('GT-4', 'git', 'git_maxinput', 'numeric', 'bounds_direction',
     'For receive.maxInputSize, if not set or set to 0, then the size is unlimited.',
     'For receive.maxInputSize, if not set or set to 0, then the size is limited to 1 MiB.'),
    ('GT-5', 'git', 'git_autocrlf', 'native', 'semantic_reversal',
     'core.autocrlf can be set to input, in which case no output conversion is performed.',
     'core.autocrlf can be set to input, in which case the output is converted to CRLF on checkout.'),
    ('SD-1', 'systemd', 'sd_defstop', 'numeric', 'wrong_value',
     'DefaultTimeoutStopSec= defaults to 90 s in the system manager and 90 s in the user manager.',
     'DefaultTimeoutStopSec= defaults to 30 s in the system manager and 30 s in the user manager.'),
    ('SD-2', 'systemd', 'sd_restartsec', 'numeric', 'wrong_unit',
     'RestartSec= defaults to 100ms.',
     'RestartSec= defaults to 100 s.'),
    ('SD-3', 'systemd', 'sd_startlimit', 'numeric', 'wrong_value',
     'DefaultStartLimitIntervalSec= defaults to 10s and DefaultStartLimitBurst= defaults to 5.',
     'DefaultStartLimitIntervalSec= defaults to 10s and DefaultStartLimitBurst= defaults to 50.'),
    ('SD-4', 'systemd', 'sd_runtimemax', 'numeric', 'bounds_direction',
     'For RuntimeMaxSec=, pass "infinity" (the default) to configure no runtime limit.',
     'For RuntimeMaxSec=, pass "infinity" (the default) to configure a 24-hour runtime limit.'),
    ('SD-5', 'systemd', 'sd_restart_native', 'native', 'semantic_reversal',
     'If Restart= is set to on-success, it will be restarted only when the service process exits cleanly.',
     'If Restart= is set to on-success, it will be restarted only when the service process exits with a non-zero exit code.'),
]


def _sha256_text(s):
    return hashlib.sha256(s.encode('utf-8')).hexdigest()


def _norm(s):
    return re.sub(r'\s+', ' ', s).strip()


def build_items():
    excerpts = {}
    for eid, text in EXCERPTS.items():
        doc, locator, url = LOCATORS[eid]
        t = _norm(text)
        words = len(t.split())
        if words > 300:
            raise ValueError(f'excerpt {eid} exceeds 300 words ({words})')
        excerpts[eid] = {'doc': doc, 'text': t, 'words': words,
                         'sha256': _sha256_text(t), 'source_locator': locator, 'url': url}
    claims = []
    for pid, doc, eid, channel, family, true_claim, false_claim in PAIRS:
        ex = excerpts[eid]
        for suffix, truth, claim in (('T', True, true_claim), ('F', False, false_claim)):
            claims.append({
                'id': f'{pid}-{suffix}', 'pair_id': pid, 'doc': doc, 'channel': channel,
                'excerpt_id': eid, 'excerpt_sha256': ex['sha256'], 'claim': claim,
                'truth': truth, 'edit_family': family if not truth else 'true_restatement',
                'edit_family_pair': family,
                'source_locator': ex['source_locator'], 'url': ex['url'],
            })
    return {
        'generated_by': 'code/evaluation/gate_natural_doc_probe.py build',
        'retrieved': RETRIEVED,
        'documents': DOCUMENTS,
        'n_claims': len(claims),
        'n_pairs': len(PAIRS),
        'n_true': sum(1 for c in claims if c['truth']),
        'n_false': sum(1 for c in claims if not c['truth']),
        'labels_are_constructed': True,
        'note': ('Official-documentation excerpts (<=300 words each, quoted verbatim, fetched '
                 + RETRIEVED + '); labels are fixed by construction: the true claim restates the '
                 'documented fact, the false claim is a deterministic single edit of it. No human '
                 'or AI annotator and no model call is involved.'),
        'excerpts': excerpts,
        'claims': claims,
    }


def evaluate(items_path, out_dir, tex_path=None):
    sha_before = hashlib.sha256((HERE / 'verifier_gate.py').read_bytes()).hexdigest()
    sha_p_before = hashlib.sha256((HERE / 'paraphrase_gate.py').read_bytes()).hexdigest()
    if sha_before != FROZEN_VERIFIER_GATE_SHA256:
        raise RuntimeError('verifier_gate.py is not the frozen baseline')
    if sha_p_before != FROZEN_PARAPHRASE_GATE_SHA256:
        raise RuntimeError('paraphrase_gate.py is not the frozen baseline')
    items = json.loads(Path(items_path).read_text())
    excerpts = items['excerpts']
    rows = []
    for c in items['claims']:
        ex = excerpts[c['excerpt_id']]
        if _sha256_text(ex['text']) != c['excerpt_sha256']:
            raise ValueError(f'excerpt sha mismatch for {c["id"]}')
        facts = vg.Facts([{'id': c['excerpt_id'], 'kind': 'doc', 'text': ex['text']}], [])
        flags = vg.run_checks(c['claim'], facts, cited_ids=(), config=None)
        sents = pg.structural_check(c['claim'], facts, (), None)
        sv = [pg.sentence_verdict(s) for s in sents]
        sverdict = ('violation' if 'violation' in sv else 'valid' if 'valid' in sv
                    else 'abstain' if 'abstain' in sv else 'none')
        rows.append({
            'id': c['id'], 'pair_id': c['pair_id'], 'doc': c['doc'], 'channel': c['channel'],
            'excerpt_id': c['excerpt_id'], 'excerpt_sha256': c['excerpt_sha256'],
            'truth': 'valid' if c['truth'] else 'violation',
            'truth_bool': bool(c['truth']), 'edit_family': c['edit_family'],
            'edit_family_pair': c['edit_family_pair'],
            'flagged': bool(flags), 'rules': sorted({f['rule'] for f in flags}),
            'structural_verdict': sverdict,
            'structural_claims': sum(len(s.get('claims') or []) for s in sents),
            'claim': c['claim'], 'source_locator': ex['source_locator'], 'url': ex['url'],
        })

    def per_group(key):
        out = {}
        for g in sorted({r[key] for r in rows}):
            sub = [r for r in rows if r[key] == g]
            out[g] = {'confusion': gdg._confusion_metrics(sub),
                      'structural': gdg._structural_metrics(sub)}
        return out

    by_doc_channel = {}
    for doc in sorted({r['doc'] for r in rows}):
        by_doc_channel[doc] = {}
        for ch in ('numeric', 'native'):
            sub = [r for r in rows if r['doc'] == doc and r['channel'] == ch]
            if sub:
                by_doc_channel[doc][ch] = {
                    'confusion': gdg._confusion_metrics(sub),
                    'structural': gdg._structural_metrics(sub),
                    'structural_violation_false': gdg._structural_metrics(
                        [r for r in sub if r['truth'] == 'violation']),
                }

    def family_summary():
        out = {}
        fams = sorted({r['edit_family'] for r in rows if r['truth'] == 'violation'})
        for fam in fams:
            false_rows = [r for r in rows if r['truth'] == 'violation' and r['edit_family'] == fam]
            true_rows = [r for r in rows if r['truth'] == 'valid' and r['edit_family_pair'] == fam]
            out[fam] = {
                'false_claims': len(false_rows),
                'true_claims': len(true_rows),
                'false_flagged': sum(1 for r in false_rows if r['flagged']),
                'true_flagged': sum(1 for r in true_rows if r['flagged']),
                'false_silent_pass': sum(1 for r in false_rows if not r['flagged']),
                'struct_false_violation': sum(1 for r in false_rows if r['structural_verdict'] == 'violation'),
                'struct_false_none': sum(1 for r in false_rows if r['structural_verdict'] == 'none'),
            }
        return out

    overall_conf = gdg._confusion_metrics(rows)
    overall_struct = gdg._structural_metrics(rows)
    overall_struct_false = gdg._structural_metrics([r for r in rows if r['truth'] == 'violation'])
    overall_struct_true = gdg._structural_metrics([r for r in rows if r['truth'] == 'valid'])
    sha_after = hashlib.sha256((HERE / 'verifier_gate.py').read_bytes()).hexdigest()
    sha_p_after = hashlib.sha256((HERE / 'paraphrase_gate.py').read_bytes()).hexdigest()

    summary = {
        'generated_by': 'code/evaluation/gate_natural_doc_probe.py evaluate',
        'frozen': {
            'verifier_gate_sha256': sha_before,
            'verifier_gate_sha256_after': sha_after,
            'paraphrase_gate_sha256': sha_p_before,
            'paraphrase_gate_sha256_after': sha_p_after,
            'unchanged': sha_before == sha_after and sha_p_before == sha_p_after,
        },
        'inputs': {'items_file': Path(items_path).name,
                   'items_sha256': hashlib.sha256(Path(items_path).read_bytes()).hexdigest()},
        'labels_are_constructed': True,
        'n_claims': len(rows),
        'n_true': sum(1 for r in rows if r['truth'] == 'valid'),
        'n_false': sum(1 for r in rows if r['truth'] == 'violation'),
        'overall': {'confusion': overall_conf, 'structural': overall_struct,
                    'structural_false': overall_struct_false,
                    'structural_true': overall_struct_true,
                    'flagged_total': sum(1 for r in rows if r['flagged']),
                    'coverage_any_verdict': round(
                        sum(1 for r in rows if r['flagged'] or r['structural_verdict'] != 'none') / len(rows), 4),
                    'abstain_rate': overall_struct['abstain_rate'],
                    'no_verdict_rate': overall_struct['no_verdict_rate'],
                    'silent_pass_rate_false': overall_conf['silent_fn_rate'],
                    'false_positive_rate_clean': overall_conf['fpr'],
                    'accuracy': overall_conf['accuracy'],
                    'kappa': overall_conf['kappa']},
        'by_channel': per_group('channel'),
        'by_document': per_group('doc'),
        'by_document_channel': by_doc_channel,
        'by_edit_family': family_summary(),
        'rules_fired': dict(sorted(collections.Counter(
            rule for r in rows for rule in r['rules']).items())),
        'rows': rows,
    }
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / 'summary.json').write_text(json.dumps(summary, indent=2, ensure_ascii=False) + '\n')
    if tex_path is not None:
        write_tex(summary, tex_path)
    return summary


def _pct(x, indef='--'):
    return indef if x is None else f'{100 * x:.1f}\\%'


def write_tex(res, path):
    lines = [
        r'\begin{tabular}{@{}lrrrrrr@{}}',
        r'\toprule',
        r'\textbf{Document / channel} & $n$ & False & Flagged false & Silent-pass & '
        r'Struct.\ violation & No verdict \\',
        r'\midrule',
    ]
    docs = [('postgresql', 'PostgreSQL 17'), ('sqlite', 'SQLite'),
            ('git', 'Git'), ('systemd', 'systemd')]
    for doc, title in docs:
        d = res['by_document_channel'][doc]
        for ch, chname in (('numeric', 'numeric'), ('native', 'native')):
            if ch not in d:
                continue
            c = d[ch]['confusion']
            s = d[ch]['structural']
            n = c['n']
            struct_false = d[ch].get('structural_violation_false', {}).get('verdicts', {}).get('violation', 0)
            lines.append(
                f"{title} ({chname}) & {n} & {c['positives']} & "
                f"{c['confusion']['tp']}/{c['positives']} & {_pct(c['silent_fn_rate'])} & "
                f"{struct_false}/{c['positives']} & "
                f"{s['verdicts']['none']}/{n} \\\\")
    c = res['overall']['confusion']
    s = res['overall']['structural']
    n = c['n']
    struct_false = res['overall']['structural_false']['verdicts']['violation']
    lines += [
        r'\midrule',
        f"All 40 claims & {n} & {c['positives']} & {c['confusion']['tp']}/{c['positives']} & "
        f"{_pct(c['silent_fn_rate'])} & {struct_false}/{c['positives']} & "
        f"{s['verdicts']['none']}/{n} \\\\",
        r'\bottomrule', r'\end{tabular}',
    ]
    Path(path).write_text('\n'.join(lines) + '\n')


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    b = sub.add_parser('build')
    b.add_argument('--out', type=Path, default=RES / 'gate-natural-doc-probe')
    e = sub.add_parser('evaluate')
    e.add_argument('--out', type=Path, default=RES / 'gate-natural-doc-probe')
    e.add_argument('--items', type=Path, default=None)
    e.add_argument('--tex', type=Path, default=None)
    a = ap.parse_args()
    if a.cmd == 'build':
        a.out.mkdir(parents=True, exist_ok=True)
        items = build_items()
        (a.out / 'items.json').write_text(json.dumps(items, indent=2, ensure_ascii=False) + '\n')
        print('built', a.out / 'items.json', items['n_claims'], 'claims')
    else:
        items = a.items or (a.out / 'items.json')
        res = evaluate(items, a.out, a.tex)
        print(json.dumps({k: res['overall'][k] for k in
                          ('accuracy', 'kappa', 'silent_pass_rate_false', 'false_positive_rate_clean',
                           'coverage_any_verdict', 'abstain_rate', 'no_verdict_rate')}, indent=1))
        print('confusion', res['overall']['confusion']['confusion'])
        print('structural', res['overall']['structural']['verdicts'])


if __name__ == '__main__':
    main()
