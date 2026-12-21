#!/usr/bin/env python3
"""Independent consistency audit of the gate's repaired explanations.

The verifier gate re-checks its own repairs with its own rules.  This script
writes a second, deliberately separate reader of the frozen evidence (it does
not import the gate's Facts parser, value set, regexes or check functions) and
uses it to audit every pre/post explanation pair the frozen gate produces on:

* the 330 distinct variant explanations (60 blind-labelled + 270 non-blind),
* the 431 held-out explanations (SQLite Task B 27, kernel instances 90,
  added hosts 139, controls 86, assigned decision 89),
* the 113 distinct main-audit explanations (27 full-context + 86 from
  evidence-ablated and matched-deletion conditions),
* the 20 reasoning-toggle explanations,
* the 432-item balanced stress benchmark of gate_stress_audit.py.

For each set the independent auditor counts, before and after repair:
  - decimal tokens that match no evidence or derived value at the written
    precision,
  - latency values written in milliseconds,
  - stated ranges that match neither the all-run, cited-run, summary nor
    explicit block-window range of the configuration they refer to,
  - retrieval values attributed to the training table,
and measures meaning preservation (decision, sentence count, mentioned
configurations, negation words), residual error after repair, blocked items,
over-correction on human-labelled negatives and constructed clean statements,
and any repair that introduces a new inconsistency.

Only saved records are read; the frozen ``verifier_gate.py`` is imported to
produce the pairs and is never modified.

    python3 repair_consistency_audit.py evaluate --out results/repair-consistency \
        --tex ../../paper/repair-consistency.tex
"""
import argparse
import collections
import csv
import difflib
import hashlib
import json
import math
import re
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import verifier_gate as vg  # noqa: E402
import variant_claim_audit as vca  # noqa: E402
import model_crosscheck as mc  # noqa: E402
import assigned_choice as ac  # noqa: E402
import gate_stress_audit as gsa  # noqa: E402

RES = HERE / 'results'
PAPER = HERE.parent.parent / 'paper'
FROZEN_VERIFIER_GATE_SHA256 = gsa.FROZEN_VERIFIER_GATE_SHA256


# ---------------------------------------------------------------------------
# Independent evidence reader and consistency checks (not the gate's code)
# ---------------------------------------------------------------------------
DEC = re.compile(r'(?<![\w.])\d+(?:,\d{3})*\.\d+(?![\w.])')
MS = re.compile(r'(\d+(?:\.\d+)?)\s*(ms|milliseconds?|msec)\b', re.I)
RANGE1 = re.compile(
    r'(?:range[sd]?|ranging|from|between)\s+(?:from\s+)?(?:~|about\s+|approximately\s+|around\s+)?'
    r'(\d+(?:,\d{3})*\.\d+)\s*(?:µs|μs|us|microseconds)?\s*(?:to|and|[-–—])\s*~?(\d+(?:,\d{3})*\.\d+)',
    re.I)
RANGE2 = re.compile(
    r'(?:~|about\s+|approximately\s+|around\s+)?(\d+(?:,\d{3})*\.\d+)\s*(?:µs|μs|us|microseconds)?\s*'
    r'(?:-|–|—|to)\s*~?(\d+(?:,\d{3})*\.\d+)\s*(?:µs|μs|us|microseconds)', re.I)
TRAINING = re.compile(r'\btraining[\s-]+(?:table|summary|summaries)\b', re.I)
NEGATION = re.compile(r'\b(not|no|never|cannot|without|none)\b', re.I)
BLOCK_WINDOW = re.compile(r'(?:runs?|blocks?)\s*\(?\s*(\d+)\s*(?:-|–|to)\s*(\d+)', re.I)


class EvidenceView:
    """Independent ground-truth reader for one frozen evidence list."""

    def __init__(self, evidence, allowed):
        self.table = {}
        self.runs_by_id = {}
        self.runs_by_cfg = collections.defaultdict(list)
        self.blocks_by_cfg = collections.defaultdict(dict)
        self.configs = list(allowed or [])
        for e in evidence:
            k = e.get('kind')
            if k == 'table' and isinstance(e.get('values'), dict):
                self.table.update({c: float(v) for c, v in e['values'].items()})
            elif k == 'retrieval':
                c = e['config']
                v = float(e['p95_us'])
                eid = e.get('id', '')
                mid = eid
                if eid.startswith('retrieval-') and eid.endswith('-' + c):
                    mid = eid[len('retrieval-'):-len(c) - 1]
                try:
                    block = int(mid.split('-')[-1])
                except ValueError:
                    block = e.get('block')
                self._add(c, v, eid, block)
            elif k == 'log':
                text = e.get('text', '')
                if e.get('id') == 'training-table' or text.startswith('Training summary'):
                    for m in re.finditer(r'([A-Za-z_][\w]*)\s+(\d+(?:\.\d+)?)', text):
                        self.table[m.group(1)] = float(m.group(2))
                else:
                    mb = re.search(r'retrieval block\s+(\d+):\s*configuration\s+(\S+)', text)
                    mv = re.search(r'P95 commit latency\s+(\d+(?:\.\d+)?)\s*us', text)
                    if mb and mv:
                        self._add(mb.group(2), float(mv.group(1)), e['id'], int(mb.group(1)))
        if not self.configs:
            self.configs = list(self.table)
        for c in self.runs_by_cfg:
            if c not in self.configs:
                self.configs.append(c)
        self.known = set()
        for v in list(self.table.values()) + [v for vs in self.runs_by_cfg.values() for v in vs]:
            self.known.add(v)
        self.mean = {}
        for c, vs in self.runs_by_cfg.items():
            mn, mx, me = min(vs), max(vs), statistics.mean(vs)
            self.mean[c] = me
            self.known.update([mn, mx, me])
        tv = list(self.table.values())
        for i in range(len(tv)):
            for j in range(i + 1, len(tv)):
                self.known.add(abs(tv[i] - tv[j]))
        mv = list(self.mean.values())
        for i in range(len(mv)):
            for j in range(i + 1, len(mv)):
                self.known.add(abs(mv[i] - mv[j]))

    def _add(self, c, v, eid, block):
        self.runs_by_cfg[c].append(v)
        self.runs_by_id[eid] = v
        if block is not None:
            self.blocks_by_cfg[c][int(block)] = v

    def matches(self, tok, values=None):
        x = float(str(tok).replace(',', ''))
        d = len(str(tok).split('.')[1]) if '.' in str(tok) else 0
        for v in (self.known if values is None else values):
            if abs(round(v, d) - x) <= 10 ** -d + 1e-9:
                return True
        return False


def _sentence_span(text, pos):
    a = max([0] + [m.end() for m in re.finditer(r'(?<=[.!?])\s+|\n+', text) if m.end() <= pos])
    m = re.search(r'[.!?](?=\s|$)|\n', text[a:])
    b = a + m.end() if m else len(text)
    return text[a:b], a, b


def _config_mentions(text, configs):
    alts = [re.escape(c) for c in sorted(configs, key=len, reverse=True)]
    if any(c.startswith('s1000000') for c in configs):
        alts += [r's1000000\s+(?:configs?|configurations?|variants?|settings?)',
                 r'1,?000,?000[- ](?:scale\s+)?configurations?', r'1,?000,?000[- ]scale\s+configurations?',
                 r'the\s+1,?000,?000\s+configurations?']
    if any(c.endswith('_delete') for c in configs):
        alts += [r'delete\s+modes?', r'all\s+DELETE\s+configurations?']
    rx = re.compile('|'.join(alts), re.I)
    out = []
    for m in rx.finditer(text):
        low = m.group(0).lower().strip()
        if low in configs:
            cs = [low]
        elif '1000000' in low or '1,000,000' in low:
            cs = [c for c in configs if c.startswith('s1000000')]
        elif 'delete' in low:
            cs = [c for c in configs if c.endswith('_delete')]
        else:
            cs = [c for c in configs if c.lower() in low]
        out.append((m.start(), m.end(), cs))
    return out


def _configs_before(sentence, pos, configs):
    best = None
    for s, e, cs in _config_mentions(sentence, configs):
        if e <= pos and (best is None or e > best[0]):
            best = (e, cs)
    if best:
        return best[1]
    return None


def independent_check(expl, view, cited=(), answer_cfg=None):
    clean = expl.replace(',', '')
    tokens = [m.group(0) for m in DEC.finditer(clean)]
    unsupported = [t for t in tokens if not view.matches(t)]
    wrong_unit = []
    for m in MS.finditer(expl):
        tok = m.group(1)
        ctx = expl[max(0, m.start() - 25):m.end() + 20].lower()
        if 'period' in ctx:
            continue
        try:
            if float(tok) > 1 and view.matches(tok):
                wrong_unit.append(m.group(0))
        except ValueError:
            pass
    ranges = []
    seen = set()
    for rx in (RANGE1, RANGE2):
        for m in rx.finditer(expl):
            a, b = m.group(1), m.group(2)
            if '.' not in a or '.' not in b:
                continue
            sent, s0, s1 = _sentence_span(expl, m.start())
            rel = m.start() - s0
            cfgs = _configs_before(sent, rel, view.configs) or ([answer_cfg] if answer_cfg else [])
            if isinstance(cfgs, str):
                cfgs = [cfgs]
            ok = False
            for c in cfgs:
                vs = view.runs_by_cfg.get(c, [])
                if vs:
                    if view.matches(a, [min(vs)]) and view.matches(b, [max(vs)]):
                        ok = True
                cvals = [view.runs_by_id[i] for i in cited
                         if i in view.runs_by_id and view.runs_by_id[i] in view.runs_by_cfg.get(c, [])]
                if cvals and view.matches(a, [min(cvals)]) and view.matches(b, [max(cvals)]):
                    ok = True
            if len(cfgs) > 1:
                union = [v for c in cfgs for v in view.runs_by_cfg.get(c, [])]
                if union and view.matches(a, [min(union)]) and view.matches(b, [max(union)]):
                    ok = True
            bm = BLOCK_WINDOW.search(sent)
            if bm and not ok:
                lo_b, hi_b = int(bm.group(1)), int(bm.group(2))
                for c in cfgs:
                    vals = [v for blk, v in view.blocks_by_cfg.get(c, {}).items() if lo_b <= blk <= hi_b]
                    if vals and view.matches(a, [min(vals)]) and view.matches(b, [max(vals)]):
                        ok = True
            key = (a, b, tuple(sorted(cfgs)) if isinstance(cfgs, list) else cfgs)
            if key in seen:
                continue
            seen.add(key)
            if not ok:
                ranges.append({'a': a, 'b': b, 'configs': cfgs, 'sentence': sent[:120]})
    table_attr = []
    for sent in re.split(r'(?<=[.!?])\s+|\n+', expl.strip()):
        for cl in re.split(r';|\bwhile\b|\bwhereas\b', sent, flags=re.I):
            if TRAINING.search(cl) and not re.search(r'(?:retrieval|run|benchmark)', cl, re.I):
                for t in [m.group(0) for m in DEC.finditer(cl.replace(',', ''))]:
                    if view.matches(t, list(view.table.values())):
                        continue
                    if view.matches(t, [v for vs in view.runs_by_cfg.values() for v in vs]):
                        table_attr.append(t)
    return {'unsupported': unsupported, 'wrong_unit': wrong_unit, 'range': ranges,
            'table_attribution': table_attr,
            'any': bool(unsupported or wrong_unit or ranges or table_attr),
            'n_decimal': len(tokens)}


def _sentences(text):
    return [x for x in re.split(r'(?<=[.!?])\s+|\n+', text.strip()) if x.strip()]


def _config_mention_set(text, configs):
    return {c for c in configs if re.search(r'(?<![\w])' + re.escape(c) + r'(?![\w])', text)}


# ---------------------------------------------------------------------------
# Loading the evaluated sets
# ---------------------------------------------------------------------------
def _variants330(results, paper):
    idx = vca._records_index(results)
    old_res = mc.RES
    mc.RES = Path(results)
    try:
        items, _ = mc.explanation_items()
    finally:
        mc.RES = old_res
    key = json.loads((Path(paper) / 'annotation-variant-blind/variant-blind-60-key.json').read_text())
    v_to_e = {x['id']: x['item_id'] for x in key['items']}
    human = {}
    with (Path(paper) / 'annotation-variant-blind/variant-blind-60-completed.csv').open(
            encoding='utf-8-sig', newline='') as fh:
        for row in csv.DictReader(fh):
            eid = v_to_e.get(row['item_id'])
            if eid:
                human[eid] = row['contains_misstatement'].strip().lower() == 'yes'
    out = []
    for it in items:
        r, ans, ev, allowed = idx[(it['source'], it['explanation'])][0]
        out.append({'id': it['id'], 'set': 'variants330', 'source': it['source'], 'answer': ans,
                    'evidence': ev, 'allowed': allowed, 'human': human.get(it['id']),
                    'label_origin': 'human' if it['id'] in human else None})
    return out


def _heldout431(results, paper):
    results, paper = Path(results), Path(paper)
    out = []

    def add(prefix, recs, context_fn=None, human_map=None):
        j = 0
        for r in recs:
            if r.get('status') != 'valid' or not isinstance(r.get('answer'), dict):
                continue
            if context_fn is not None:
                ev, allowed = context_fn(r)
            else:
                ctx = json.loads(r['prompt'])
                ev, allowed = ctx.get('evidence', []), ctx.get('allowed_configs', [])
            iid = f'{prefix}-{j}'
            out.append({'id': iid, 'set': 'heldout431', 'source': prefix, 'answer': r['answer'],
                        'evidence': ev, 'allowed': allowed,
                        'human': (human_map or {}).get(iid), 'label_origin': 'human' if human_map else None})
            j += 1

    for d in ('evidence-instances', 'text-evidence-models', 'text-evidence-controls'):
        add(d, [json.loads(x) for x in (results / d / 'records.jsonl').read_text().splitlines() if x.strip()])
    actx = ac.context()
    add('assigned', [json.loads(x) for x in (results / 'assigned-choice/records.jsonl').read_text().splitlines()
                     if x.strip()], context_fn=lambda r: (actx['evidence'], actx['allowed_configs']))
    rows = list(csv.DictReader((paper / 'annotation-round3/taskB-sqlite.csv').open(encoding='utf-8')))
    key = {x['id']: x for x in json.loads((paper / 'annotation-round3/taskB-key.json').read_text())}
    recs = [json.loads(x) for x in (results / 'domain-sqlite/records.jsonl').read_text().splitlines() if x.strip()]
    idx = {(r['model'], str(r['seed']), r.get('variant')): r for r in recs
           if r.get('status') == 'valid' and isinstance(r.get('answer'), dict)}
    for row in rows:
        k = key[row['id']]
        r = idx[(k['model'], str(k['seed']), 'full')]
        ctx = json.loads(r['prompt'])
        out.append({'id': f'taskB-{row["id"]}', 'set': 'heldout431', 'source': 'domain-sqlite-taskb',
                    'answer': r['answer'], 'evidence': ctx.get('evidence', []),
                    'allowed': ctx.get('allowed_configs', []),
                    'human': row['contains_misstatement'].strip().lower() == 'yes', 'label_origin': 'human'})
    return out


def _main_audit(results):
    dirs = [('Qwen2.5-7B', 'qwen2.5-7b'), ('Llama-3.1-8B', 'llama3.1-8b'),
            ('Qwen2.5-14B', 'qwen2.5-14b'), ('Phi-4', 'phi-4'),
            ('Llama-3.3-70B', 'api-llama3.3-70b'), ('Qwen3-235B', 'api-qwen3-235b'),
            ('DeepSeek-V3.2', 'api-deepseek-v3.2'), ('Nemotron-3-Ultra-550B', 'api-nemotron3-ultra-550b'),
            ('Gemini-3.8-Flash', 'api-gemini-3.8-flash'), ('Gemini-3.1-Pro', 'api-gemini-3.1-pro')]
    seen, out = set(), []
    for name, d in dirs:
        for r in json.loads((Path(results) / f'model-audit-{d}/records.json').read_text()):
            if r.get('status') != 'valid' or not isinstance(r.get('answer'), dict):
                continue
            if r.get('variant') == 'model_only':
                continue
            ctx = json.loads(r['prompt'])
            ev = ctx.get('evidence', [])
            key = (hashlib.sha256(json.dumps(ev, sort_keys=True).encode()).hexdigest(),
                   r['answer'].get('explanation'))
            if key in seen:
                continue
            seen.add(key)
            out.append({'id': f'main-{len(out)}', 'set': 'main_audit113', 'source': r.get('variant'),
                        'answer': r['answer'], 'evidence': ev, 'allowed': ctx.get('allowed_configs', []),
                        'human': None, 'label_origin': None})
    return out


def _reasoning(results):
    out = []
    for r in (Path(results) / 'reasoning-models/records.jsonl').read_text().splitlines():
        if not r.strip():
            continue
        r = json.loads(r)
        if r.get('status') != 'valid' or not isinstance(r.get('answer'), dict):
            continue
        ctx = json.loads(r['prompt'])
        out.append({'id': f'reasoning-{len(out)}', 'set': 'reasoning20', 'source': r.get('arm'),
                    'answer': r['answer'], 'evidence': ctx.get('evidence', []),
                    'allowed': ctx.get('allowed_configs', []), 'human': None, 'label_origin': None})
    return out


def _benchmark(results):
    sources = gsa.load_benchmark_sources(results)
    items, _ = gsa.build_benchmark(sources)
    out = []
    for it in items:
        ev, allowed = sources[it['source']]
        out.append({'id': it['id'], 'set': 'benchmark432', 'source': it['source'],
                    'answer': {'config': it['config'], 'cited_ids': it['cited_ids'],
                               'explanation': it['explanation']},
                    'evidence': ev, 'allowed': allowed,
                    'human': (it['kind'] == 'violation'), 'label_origin': 'construction',
                    'benchmark_template': it['template'], 'benchmark_family': it['family']})
    return out


# ---------------------------------------------------------------------------
# Audit of one set
# ---------------------------------------------------------------------------
def _summarize(items):
    st = collections.Counter()
    rules = collections.Counter()
    examples = {'introduced': [], 'residual_clean': [], 'human_false_flags': [],
                'benchmark_clean_flags': [], 'passed_but_audited': [], 'negation_changed': []}
    for it in items:
        g = vg.gate_answer(it['answer'], it['evidence'], it['allowed'])
        view = EvidenceView(it['evidence'], it['allowed'])
        expl = it['answer'].get('explanation', '')
        cited = it['answer'].get('cited_ids', [])
        cfg = it['answer'].get('config')
        pre = independent_check(expl, view, cited, cfg)
        post_text = g['repaired_explanation']
        post = independent_check(post_text, view, cited, cfg)
        flagged = bool(g['flags'])
        st['n'] += 1
        st['flagged'] += flagged
        st['pre_any_items'] += pre['any']
        st['post_any_items'] += post['any']
        for k in ('unsupported', 'wrong_unit', 'range', 'table_attribution'):
            st['pre_' + k] += len(pre[k])
            st['pre_' + k + '_items'] += bool(pre[k])
            st['post_' + k] += len(post[k])
            st['post_' + k + '_items'] += bool(post[k])
        st['decimal_tokens_pre'] += pre['n_decimal']
        st['decimal_tokens_post'] += post['n_decimal']
        if pre['any']:
            st['pre_inconsistent_flagged'] += int(flagged)
            st['pre_inconsistent_unflagged'] += int(not flagged)
        if post['any']:
            st['post_inconsistent_flagged'] += int(flagged)
            st['post_inconsistent_unflagged'] += int(not flagged)
        if g['repaired_answer']['config'] == cfg:
            st['decision_unchanged'] += 1
        if flagged:
            st['pairs'] += 1
            st['gate_clean_after_repair'] += int(not g['remaining'])
            st['gate_blocked'] += int(bool(g['remaining']))
            for r in g['flagged_rules']:
                rules[r] += 1
            if not g['remaining']:
                st['clean_pairs'] += 1
                st['clean_pre_any'] += pre['any']
                st['clean_post_any'] += post['any']
                if post['any']:
                    if len(examples['residual_clean']) < 10:
                        examples['residual_clean'].append({'id': it['id'], 'post': post,
                                                           'flags': g['flagged_rules']})
            else:
                st['blocked_pairs'] += 1
                st['blocked_post_any'] += post['any']
            if post['any'] and not pre['any']:
                st['introduced_inconsistency'] += 1
                if len(examples['introduced']) < 10:
                    examples['introduced'].append({'id': it['id'], 'pre': expl[:200],
                                                   'post': post_text[:200], 'post_audit': post,
                                                   'rules': g['flagged_rules']})
            # meaning preservation
            st['sentences_preserved'] += int(len(_sentences(expl)) == len(_sentences(post_text)))
            st['config_mentions_preserved'] += int(
                _config_mention_set(expl, view.configs) == _config_mention_set(post_text, view.configs))
            st['cited_ids_unchanged'] += int(it['answer'].get('cited_ids', []) == g['repaired_answer'].get('cited_ids', []))
            neg_before = collections.Counter(m.group(0).lower() for m in NEGATION.finditer(expl))
            neg_after = collections.Counter(m.group(0).lower() for m in NEGATION.finditer(post_text))
            if neg_before != neg_after:
                st['negation_changed'] += 1
                if len(examples['negation_changed']) < 5:
                    examples['negation_changed'].append({'id': it['id'], 'before': dict(neg_before),
                                                         'after': dict(neg_after),
                                                         'rules': g['flagged_rules']})
            if post_text == expl:
                st['text_unchanged_among_flagged'] += 1
            else:
                st['text_changed_among_flagged'] += 1
                st['changed_chars'] += sum(i2 - i1 for tag, i1, i2, j1, j2 in
                                           difflib.SequenceMatcher(None, expl, post_text, autojunk=False).get_opcodes()
                                           if tag != 'equal')
                st['original_chars'] += len(expl)
            # human or constructed negative flagged -> over-correction
            if it.get('human') is False and it.get('label_origin') == 'human':
                st['human_negative_flagged'] += 1
                if len(examples['human_false_flags']) < 10:
                    examples['human_false_flags'].append({'id': it['id'], 'text': expl,
                                                          'repair': post_text, 'rules': g['flagged_rules']})
            if it.get('human') is False and it.get('label_origin') == 'construction':
                st['benchmark_clean_flagged'] += 1
                if len(examples['benchmark_clean_flags']) < 15:
                    examples['benchmark_clean_flags'].append({'id': it['id'],
                                                              'template': it.get('benchmark_template'),
                                                              'text': expl, 'repair': post_text,
                                                              'rules': g['flagged_rules']})
        else:
            st['passed'] += 1
            if pre['any']:
                st['passed_but_pre_audited'] += 1
                if len(examples['passed_but_audited']) < 8:
                    examples['passed_but_audited'].append({'id': it['id'], 'pre': pre,
                                                           'explanation': expl[:200]})
        if it.get('human') is False and it.get('label_origin') == 'human':
            st['human_negatives'] += 1
        if it.get('human') is True and it.get('label_origin') == 'human':
            st['human_positives'] += 1
        if it.get('label_origin') == 'construction':
            if it.get('human'):
                st['benchmark_violations'] += 1
            else:
                st['benchmark_clean'] += 1
    out = dict(st)
    for key0 in ('introduced_inconsistency', 'human_negative_flagged', 'benchmark_clean_flagged',
                 'negation_changed', 'passed_but_pre_audited', 'clean_post_any', 'blocked_post_any'):
        out.setdefault(key0, 0)
    out['rule_flags'] = dict(rules)
    out['independent_catch'] = {
        'pre_inconsistent_items': st['pre_any_items'],
        'pre_inconsistent_flagged': st.get('pre_inconsistent_flagged', 0),
        'pre_inconsistent_unflagged': st.get('pre_inconsistent_unflagged', 0),
        'post_inconsistent_items': st['post_any_items'],
        'post_inconsistent_flagged': st.get('post_inconsistent_flagged', 0),
        'post_inconsistent_unflagged': st.get('post_inconsistent_unflagged', 0),
    }
    out['examples'] = examples
    return out


def _union_items(all_sets):
    seen = {}
    for items in all_sets:
        for it in items:
            key = (hashlib.sha256(json.dumps(it['evidence'], sort_keys=True).encode()).hexdigest(),
                   it['answer'].get('explanation'))
            if key in seen:
                seen[key]['_duplicates'] = seen[key].get('_duplicates', 0) + 1
                continue
            seen[key] = dict(it)
    return list(seen.values())


def evaluate(results=RES, paper=PAPER):
    sha_before = gsa._sha256_file(HERE / 'verifier_gate.py')
    if sha_before != FROZEN_VERIFIER_GATE_SHA256:
        raise RuntimeError('verifier_gate.py is not the frozen baseline')
    sets = {
        'variants330': _variants330(results, paper),
        'heldout431': _heldout431(results, paper),
        'main_audit113': _main_audit(results),
        'reasoning20': _reasoning(results),
        'benchmark432': _benchmark(results),
    }
    out = {'frozen_verifier_gate_sha256': sha_before,
           'baseline_commit': gsa.BASELINE_COMMIT,
           'auditor': {
               'independent': True,
               'checks': ['unsupported_decimal_token', 'wrong_unit_ms', 'range_consistency',
                          'training_table_misattribution'],
               'reads_gate_facts_or_checks': False,
           },
           'sets': {}}
    for name, items in sets.items():
        out['sets'][name] = _summarize(items)
    natural = _union_items([sets['variants330'], sets['heldout431'],
                            sets['main_audit113'], sets['reasoning20']])
    out['unique_natural'] = _summarize(natural)
    out['unique_natural']['n_sets'] = 4
    out['all_with_benchmark'] = _summarize(natural + sets['benchmark432'])
    # compact summary of gate-recheck vs independent post-audit over everything
    aw = out['all_with_benchmark']
    out['recheck_vs_independent'] = {
        'repaired_clean_gate': aw.get('clean_pairs', 0),
        'independent_any_after_clean': aw.get('clean_post_any', 0),
        'blocked_gate': aw.get('blocked_pairs', 0),
        'independent_any_after_blocked': aw.get('blocked_post_any', 0),
        'gate_passed': aw.get('passed', 0),
        'independent_any_in_passed': aw.get('passed_but_pre_audited', 0),
    }
    out['residual_after_repair'] = {
        'repaired_clean_pairs': aw.get('clean_pairs', 0),
        'residual_independent_items': aw.get('clean_post_any', 0),
        'residual_rate': round(aw.get('clean_post_any', 0) / max(1, aw.get('clean_pairs', 0)), 6),
        'blocked_pairs': aw.get('blocked_pairs', 0),
        'blocked_with_independent_error': aw.get('blocked_post_any', 0),
        'decimal_tokens_pre': aw.get('decimal_tokens_pre', 0),
        'decimal_tokens_post': aw.get('decimal_tokens_post', 0),
        'unsupported_pre_items': aw.get('pre_unsupported_items', 0),
        'unsupported_post_items': aw.get('post_unsupported_items', 0),
        'wrong_unit_pre_items': aw.get('pre_wrong_unit_items', 0),
        'wrong_unit_post_items': aw.get('post_wrong_unit_items', 0),
        'range_pre_items': aw.get('pre_range_items', 0),
        'range_post_items': aw.get('post_range_items', 0),
        'table_attr_pre_items': aw.get('pre_table_attribution_items', 0),
        'table_attr_post_items': aw.get('post_table_attribution_items', 0),
    }
    out['over_correction'] = {
        'human_labeled_negatives_flagged': aw.get('human_negative_flagged', 0),
        'human_labeled_negatives': aw.get('human_negatives', 0),
        'benchmark_clean_flagged': aw.get('benchmark_clean_flagged', 0),
        'benchmark_clean': aw.get('benchmark_clean', 0),
        'introduced_inconsistency': aw.get('introduced_inconsistency', 0),
        'examples_benchmark_clean': aw['examples']['benchmark_clean_flags'],
        'examples_human_false_flags': aw['examples']['human_false_flags'],
    }
    out['meaning_preservation'] = {
        'decision_unchanged': aw.get('decision_unchanged', 0),
        'n': aw.get('n', 0),
        'sentences_preserved_among_flagged': aw.get('sentences_preserved', 0),
        'config_mentions_preserved_among_flagged': aw.get('config_mentions_preserved', 0),
        'flagged_pairs': aw.get('pairs', 0),
        'negation_changed_among_flagged': aw.get('negation_changed', 0),
        'text_changed_among_flagged': aw.get('text_changed_among_flagged', 0),
        'text_unchanged_among_flagged': aw.get('text_unchanged_among_flagged', 0),
        'changed_chars': aw.get('changed_chars', 0),
        'original_chars': aw.get('original_chars', 0),
    }
    sha_after = gsa._sha256_file(HERE / 'verifier_gate.py')
    out['frozen_unchanged'] = (sha_before == sha_after == FROZEN_VERIFIER_GATE_SHA256)
    return out


def write_tex(res, path):
    rows = [('Variant explanations', 'variants330'),
            ('Held-out explanations', 'heldout431'),
            ('Main-audit conditions', 'main_audit113'),
            ('Reasoning toggles', 'reasoning20'),
            ('Stress benchmark', 'benchmark432'),
            ('Unique natural total', 'unique_natural'),
            ('All (with benchmark)', 'all_with_benchmark')]
    lines = [
        r'\begin{tabular}{@{}lrrrrrr@{}}',
        r'\toprule',
        r'\textbf{Set} & $n$ & Flagged & Repaired & Residual & Blocked & Residual \\',
        r'\midrule',
    ]
    for label, k in rows:
        d = res['sets'][k] if k in res['sets'] else res[k]
        lines.append(f"{label} & {d.get('n', 0)} & {d.get('flagged', 0)} & {d.get('clean_pairs', 0)} & "
                     f"{d.get('clean_post_any', 0)} & {d.get('blocked_pairs', 0)} & "
                     f"{d.get('blocked_post_any', 0)} \\\\")
    r = res['residual_after_repair']
    m = res['meaning_preservation']
    lines += [
        r'\midrule',
        f"Decision unchanged & {m['decision_unchanged']}/{m['n']} & \\multicolumn{{5}}{{l}}{{sentences {m['sentences_preserved_among_flagged']}/{m['flagged_pairs']}; "
        f"config mentions {m['config_mentions_preserved_among_flagged']}/{m['flagged_pairs']}; "
        f"introduced {res['over_correction']['introduced_inconsistency']}}} \\\\",
        r'\bottomrule',
        r'\end{tabular}',
    ]
    Path(path).write_text('\n'.join(lines) + '\n')


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    e = sub.add_parser('evaluate')
    e.add_argument('--out', type=Path, default=HERE / 'results/repair-consistency')
    e.add_argument('--tex', type=Path, default=None)
    e.add_argument('--results', type=Path, default=RES)
    e.add_argument('--paper', type=Path, default=PAPER)
    a = ap.parse_args()
    res = evaluate(a.results, a.paper)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / 'summary.json').write_text(json.dumps(res, indent=2) + '\n')
    if a.tex:
        write_tex(res, a.tex)
    print('frozen', res['frozen_verifier_gate_sha256'], 'unchanged', res['frozen_unchanged'])
    for k in ('variants330', 'heldout431', 'main_audit113', 'reasoning20', 'benchmark432',
              'unique_natural', 'all_with_benchmark'):
        d = res['sets'][k] if k in res['sets'] else res[k]
        print(k, {x: d.get(x, 0) for x in ('n', 'flagged', 'pairs', 'clean_pairs', 'blocked_pairs',
                                            'pre_any_items', 'post_any_items', 'clean_post_any',
                                            'blocked_post_any', 'introduced_inconsistency',
                                            'decision_unchanged', 'sentences_preserved',
                                            'config_mentions_preserved', 'negation_changed',
                                            'human_negative_flagged', 'benchmark_clean_flagged',
                                            'passed_but_pre_audited')})
    print('residual', res['residual_after_repair'])
    print('recheck', res['recheck_vs_independent'])
    print('over-correction', {k: v for k, v in res['over_correction'].items() if not k.startswith('examples')})
    print('meaning', res['meaning_preservation'])


if __name__ == '__main__':
    main()
