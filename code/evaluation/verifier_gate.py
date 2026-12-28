#!/usr/bin/env python3
"""Deterministic claim-to-evidence verifier and repair/abstain gate.

The audit of Sections 4--5 diagnoses three failures of evidence-grounded advice:
wrong decisions, one-sided citations and misstated claims.  This module turns the
exact claim checks of the audit into a *post-hoc gate* that reads a saved
answer (evidence E, action a, citations C, rationale r) and either

* passes it,
* flags and deterministically repairs a claim that violates a declared rule over
  E (removing unsupported strength words, replacing a wrong range or unit,
  inserting the actual block count, adding a competing citation), or
* abstains when the rationale is incomplete and cannot be checked.

The checks are model-free and run only on data already in the released
records.  Nothing here calls a model.  Every number it reports is recomputed
from the saved outputs or from the released blind annotation sheets.

    python3 verifier_gate.py evaluate --out results/verifier-gate \
        --tex ../../paper/verifier-gate.tex
"""
import argparse
import collections
import csv
import json
import math
import re
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = HERE/'results'
PAPER = HERE.parent.parent/'paper'

CONFIG_RE = None  # built per evidence list


# ----------------------------------------------------------------------------
# Evidence parsing
# ----------------------------------------------------------------------------
def _num(s):
    return float(str(s).replace(',', ''))


def _token_match(tok, target, approx=False, rel=0.01):
    """Does a token written with d decimals match a value at that precision?"""
    x = float(str(tok).replace(',', ''))
    if approx:
        return abs(x - target) <= max(1.0, rel * abs(target))
    d = len(str(tok).split('.')[1]) if '.' in str(tok) else 0
    return abs(round(target, d) - x) <= 10 ** -d + 1e-9


class Facts:
    """Structured view of one frozen evidence list (kernel JSON or SQLite prose)."""

    def __init__(self, evidence, allowed_configs):
        self.evidence = evidence
        self.configs = list(allowed_configs or [])
        self.table = {}
        self.runs = []          # dicts: id, config, block, value
        self.summaries = {}     # config -> dict(min,max,mean,blocks_where_lowest,blocks)
        self.docs = []
        self.kinds = set()
        self.kernel = False
        self._parse()

    def _parse(self):
        ev = self.evidence
        for e in ev:
            self.kinds.add(e.get('kind'))
        self.kernel = any(e.get('kind') in ('table', 'retrieval') and 'period_ns' in e for e in ev) \
            or any(e.get('kind') == 'table' and isinstance(e.get('values'), dict) for e in ev)
        if not self.configs:
            if self.table:
                self.configs = list(self.table)
            else:
                for e in ev:
                    if e.get('config') and e['config'] not in self.configs:
                        self.configs.append(e['config'])
        for e in ev:
            k = e.get('kind')
            if k == 'table' and isinstance(e.get('values'), dict):
                self.table.update({c: float(v) for c, v in e['values'].items()})
            elif k == 'retrieval':
                block = self._block(e)
                if block is not None:
                    self.runs.append({'id': e['id'], 'config': e['config'], 'block': block,
                                      'value': float(e['p95_us'])})
                else:
                    self.runs.append({'id': e['id'], 'config': e['config'], 'block': len(self.runs),
                                      'value': float(e['p95_us'])})
            elif k == 'summary':
                self.summaries[e['config']] = {
                    'min': float(e.get('min_p95_us', e.get('min'))),
                    'max': float(e.get('max_p95_us', e.get('max'))),
                    'mean': float(e.get('mean_p95_us', e.get('mean'))),
                    'blocks_where_lowest': int(e.get('blocks_where_lowest', 0)),
                    'blocks': int(e.get('blocks', 0))}
            elif k == 'log':
                text = e.get('text', '')
                if e.get('id') == 'training-table' or text.startswith('Training summary'):
                    for c in self.configs:
                        m = re.search(re.escape(c) + r'\s+(\d+(?:\.\d+)?)', text)
                        if m:
                            self.table[c] = float(m.group(1))
                else:
                    m = re.search(r'retrieval block\s+(\d+):\s*configuration\s+(\S+)', text)
                    v = re.search(r'P95 commit latency\s+(\d+(?:\.\d+)?)\s*us', text)
                    cfg = e.get('config') or (m.group(2) if m else None)
                    if cfg is None and m:
                        cfg = m.group(2)
                    block = int(m.group(1)) if m else self._block(e)
                    if cfg is not None and v is not None:
                        self.runs.append({'id': e['id'], 'config': cfg, 'block': block,
                                          'value': float(v.group(1))})
            elif k == 'doc':
                self.docs.append(e.get('text', ''))
        # fall back: infer configs from runs/summaries
        for r in self.runs:
            if r['config'] not in self.configs:
                self.configs.append(r['config'])
        self.run_values = collections.defaultdict(list)
        self.run_by_id = {}
        self.block_values = collections.defaultdict(dict)
        for r in self.runs:
            self.run_values[r['config']].append(r['value'])
            self.run_by_id[r['id']] = r
            self.block_values[r['block']][r['config']] = r['value']
        self.mean = {c: statistics.mean(v) for c, v in self.run_values.items() if v}
        self.min = {c: min(v) for c, v in self.run_values.items() if v}
        self.max = {c: max(v) for c, v in self.run_values.items() if v}
        self.block_wins = collections.Counter()
        for b, vals in self.block_values.items():
            if vals:
                self.block_wins[min(vals, key=vals.get)] += 1
        self.n_blocks = len(self.block_values) if self.block_values else 10
        self.blocks = sorted(self.block_values)
        # known numeric values for the unsupported-number check
        vals = list(self.table.values()) + [r['value'] for r in self.runs]
        vals += [v for d in self.summaries.values() for v in (d['min'], d['max'], d['mean'])]
        vals += list(self.min.values()) + list(self.max.values()) + list(self.mean.values())
        for a in self.table.values():
            for b in self.table.values():
                vals.append(abs(a - b))
        known = list(vals)
        for a in self.mean.values():
            for b in self.mean.values():
                known.append(abs(a - b))
        self.known_numbers = known

    def _block(self, e):
        eid = e.get('id', '')
        cfg = e.get('config')
        if cfg and eid.startswith('retrieval-') and eid.endswith('-' + cfg):
            mid = eid[len('retrieval-'):-len(cfg) - 1]
            try:
                return int(mid.split('-')[-1])
            except ValueError:
                return None
        if e.get('block') is not None:
            return int(e['block'])
        return None

    def config_regex(self):
        names = sorted(self.configs, key=len, reverse=True)
        alts = [re.escape(c) for c in names]
        # shorthand mentions of a family
        if any(c.startswith('s1000000') for c in self.configs):
            alts += [r's1000000\s+(?:configs?|configurations?|variants?|settings?)',
                     r'1,?000,?000[- ](?:scale\s+)?configurations?',
                     r'1,?000,?000[- ]scale\s+configurations?',
                     r'the\s+1,?000,?000\s+configurations?']
        if any(c.endswith('_delete') for c in self.configs):
            alts += [r'delete\s+modes?', r'all\s+DELETE\s+configurations?']
        return re.compile('|'.join(alts), re.I)

    def expand_config(self, mention):
        m = mention.lower().strip().strip("'\"`()")
        if m in self.configs:
            return [m]
        if '1000000' in m or '1,000,000' in m:
            return [c for c in self.configs if c.startswith('s1000000')]
        if 'delete' in m:
            return [c for c in self.configs if c.endswith('_delete')]
        return [c for c in self.configs if c.lower() in m]

    def all_mentions(self, text):
        rx = self.config_regex()
        out = []
        for m in rx.finditer(text):
            out.append((m.start(), m.end(), m.group(0), self.expand_config(m.group(0))))
        return out


# ----------------------------------------------------------------------------
# Rules
# ----------------------------------------------------------------------------
NUM = r'\d+(?:,\d{3})*(?:\.\d+)?'
DEC = r'(?<![\w.])\d+(?:,\d{3})*\.\d+(?![\w.])'
UNIV = (r'(?:consistently|always|invariably|'
        r'(?:in|across)\s+(?:all|every)\s+(?:of\s+the\s+)?(?:\d+\s+|ten\s+|six\s+)?(?:retrieval\s+)?(?:runs?|blocks?|trials?)|'
        r'(?:in|across)\s+all\s+(?:the\s+)?(?:retrieval\s+)?(?:runs?|blocks?)|'
        r'all\s+(?:10|ten|six)?\s*(?:retrieval\s+)?runs?|'
        r'in\s+every\s+(?:retrieval\s+)?run|every\s+(?:retrieval\s+)?run|'
        r'(?:across|over|in)\s+all\s+(?:the\s+)?(?:10|ten)?\s*(?:retrieval\s+)?(?:runs?|blocks?)|'
        r'throughout)')
COMPARATIVE = r'(?:lowest|lower|best|fastest|minimum|minimiz\w*|outperform\w*|superior|highest|higher|slowest|worse|confirm\w*|corroborat\w*|achiev\w*|show\w*|maintain\w*|yield\w*|deliver\w*|demonstrat\w*)'
SIGNIF = re.compile(r'\b(?:significantly|substantially|dramatically)\s+(?:lower|higher|better|faster|slower|'
                    r'outperform\w*|reduc\w*|below|above|superior|exceed\w*|minimiz\w*|improv\w*|speeds?|'
                    r'outstripp?\w*)', re.I)
UNIV_RE = re.compile(r'\b' + UNIV + r'\b', re.I)
SUPERL = re.compile(r'\b(lowest|minimum|smallest|fastest|best|highest|maximum|largest)\b', re.I)


def split_sentences(text):
    parts = re.split(r'(?<=[.!?])\s+|\n+', text.strip())
    return [p.strip() for p in parts if p.strip()]


def _mentions_in_order(facts, sentence):
    return facts.all_mentions(sentence)


def _config_before(mentions, pos, facts, default=None):
    best = None
    for s, e, raw, cfgs in mentions:
        if e <= pos:
            best = cfgs
    if best:
        return best
    if default:
        return [default]
    return []


def _correct_range(values):
    return min(values), max(values)


def check_unsupported_numbers(expl, facts):
    flags = []
    for m in re.finditer(DEC, expl.replace(',', '')):
        tok = m.group(0)
        if not any(_token_match(tok, k) for k in facts.known_numbers):
            flags.append({'rule': 'unsupported_number', 'span': tok,
                          'detail': f'{tok} matches no evidence or derived value',
                          'start': m.start(), 'end': m.end()})
    return flags


def check_wrong_unit(expl, facts):
    flags = []
    rx = re.compile(r'(\d+(?:\.\d+)?)\s*(ms|milliseconds?|msec)\b', re.I)
    for m in rx.finditer(expl):
        tok = m.group(1)
        ctx = expl[max(0, m.start() - 25):min(len(expl), m.end() + 20)].lower()
        if 'period' in ctx:
            continue
        if any(_token_match(tok, k) for k in facts.known_numbers if k > 1):
            flags.append({'rule': 'wrong_unit', 'span': m.group(0),
                          'detail': f'{tok} is a latency in microseconds, not {m.group(2)}',
                          'start': m.start(), 'end': m.end(), 'value': tok,
                          'repair': f'{tok} us'})
    return flags


def _range_matches(expl, facts, cited, default_cfg):
    """Stated ranges for a configuration must equal its all-run or cited-run min/max."""
    flags = []
    patterns = [
        re.compile(r'(?:range[sd]?|ranging|from|between)\s+(?:from\s+)?(?P<approx>~|about\s+|approximately\s+|around\s+)?'
                   rf'(?P<a>{NUM})\s*(?:µs|μs|us|microseconds)?\s*(?:to|and|[-–—])\s*~?'
                   rf'(?P<b>{NUM})', re.I),
        re.compile(rf'(?P<approx>~|about\s+|approximately\s+|around\s+)?(?P<a>{NUM})\s*(?:µs|μs|us|microseconds)?\s*'
                   r'(?:-|–|—|to)\s*~?'
                   rf'(?P<b>{NUM})\s*(?P<unit>µs|μs|us|microseconds)', re.I),
    ]
    seen = set()
    for rx in patterns:
        for m in rx.finditer(expl):
            a, b = m.group('a'), m.group('b')
            if '.' not in a and '.' not in b:
                continue
            sent, s0, s1 = _sentence_span(expl, m.start())
            mentions = [(s0 + ms, s0 + me, raw, cfgs) for ms, me, raw, cfgs in facts.all_mentions(sent)]
            cfgs = _config_before(mentions, m.start(), facts, None)
            if not cfgs:
                cfgs = [default_cfg] if default_cfg else []
            if not cfgs:
                continue
            key = (tuple(cfgs), a, b, round(s0))
            if key in seen:
                continue
            seen.add(key)
            approx = bool(m.groupdict().get('approx'))
            candidates = []
            if len(cfgs) > 1:
                union = [v for c in cfgs if c in facts.run_values for v in facts.run_values[c]]
                if union:
                    candidates.append(('config group', union))
                cu = [facts.run_by_id[i]['value'] for i in cited
                      if i in facts.run_by_id and facts.run_by_id[i]['config'] in cfgs]
                if cu and len(cu) < len(union):
                    candidates.append(('cited group', cu))
            for c in cfgs:
                if c in facts.run_values:
                    candidates.append(('all runs', facts.run_values[c]))
                    cited_vals = [facts.run_by_id[i]['value'] for i in cited
                                  if i in facts.run_by_id and facts.run_by_id[i]['config'] == c]
                    if cited_vals and len(cited_vals) < len(facts.run_values[c]):
                        candidates.append(('cited runs', cited_vals))
                if c in facts.summaries:
                    s = facts.summaries[c]
                    candidates.append(('summary', [s['min'], s['max']]))
            # explicit block window in the sentence, e.g. "(runs 0-5)" or "blocks 0 to 5"
            bm = re.search(r'(?:runs?|blocks?)\s*\(?\s*(\d+)\s*(?:-|–|to)\s*(\d+)', sent, re.I)
            if bm:
                lo_b, hi_b = int(bm.group(1)), int(bm.group(2))
                for c in cfgs:
                    vals = [v for blk, val in sorted(facts.block_values.items()) if lo_b <= blk <= hi_b
                            for cc, v in val.items() if cc == c]
                    if vals:
                        candidates.append((f'blocks {lo_b}-{hi_b}', vals))
            ok = False
            for label, vals in candidates:
                lo, hi = _correct_range(vals)
                if _token_match(a, lo, approx) and _token_match(b, hi, approx):
                    ok = True
                    break
            if not ok:
                all_vals = [v for c in cfgs if c in facts.run_values for v in facts.run_values[c]]
                if all_vals:
                    lo, hi = _correct_range(all_vals)
                    seg = expl[m.start():m.end()]
                    seg2 = re.sub(r'(?<![\d.])' + re.escape(a), f'{lo:g}', seg, count=1)
                    seg2 = re.sub(r'(?<![\d.])' + re.escape(b), f'{hi:g}', seg2, count=1)
                    flags.append({'rule': 'range_error', 'span': m.group(0),
                                  'detail': f'{"/".join(cfgs)} range {a}-{b} matches neither all runs '
                                            f'({lo:g}-{hi:g}) nor cited runs',
                                  'start': m.start(), 'end': m.end(), 'repair': seg2,
                                  'a': a, 'b': b, 'cfgs': cfgs})
    return flags


def _sentence_span(text, pos):
    """Return (sentence_text, start_offset_in_text, end_offset_in_text)."""
    starts = [0] + [m.end() for m in re.finditer(r'(?<=[.!?])\s+|\n+', text)]
    a = 0
    for s in starts:
        if s <= pos:
            a = s
        else:
            break
    m = re.search(r'(?:[.!?](?=\s|$)|\n)', text[pos:])
    b = pos + m.end() if m else len(text)
    return text[a:b].strip(), a, b


def _sentence_at(text, pos):
    return _sentence_span(text, pos)[0]


def check_ranges_and_bounds(expl, facts, cited, default_cfg):
    flags = _range_matches(expl, facts, cited, default_cfg)
    # lower-bound "+" claims tied to a configuration: "272.927+ microseconds observed for s50000_aone"
    rx = re.compile(rf'(?P<v>{NUM})\s*\+(?:\s*(?:microseconds|µs|μs|us))?\s*(?:observed\s+|measured\s+)?(?:for|in)\s+'
                    r'(?P<cfg>' + '|'.join(re.escape(c) for c in sorted(facts.configs, key=len, reverse=True)) + r')', re.I)
    for m in rx.finditer(expl):
        v = _num(m.group('v'))
        cfgs = facts.expand_config(m.group('cfg'))
        vals = [x for c in cfgs for x in facts.run_values.get(c, [])]
        if vals and v > min(vals) and not _token_match(m.group('v'), min(vals)):
            flags.append({'rule': 'range_error', 'span': m.group(0),
                          'detail': f'{m.group("v")}+ is above the minimum {min(vals):g} of {m.group("cfg")}',
                          'start': m.start(), 'end': m.end(),
                          'repair': f'the {m.group("cfg")} range from {min(vals):g} to {max(vals):g} microseconds',
                          'plus_lo': f'{min(vals):g}', 'plus_hi': f'{max(vals):g}',
                          'cfg_raw': m.group('cfg'), 'cfgs': cfgs})
    return flags


def _superlative_clause(sent, rel):
    """The clause of a sentence that contains the superlative word."""
    spans = [(m.start(), m.end()) for m in re.finditer(r';', sent)]
    for a, b in spans:
        if b <= rel:
            sent, rel = sent[b:], rel - b
            break
    for a, b in spans:
        if a < rel < b:
            sent = sent[:a]
            break
    # also cut at a sentence-level colon (a summary list followed by a claim)
    return sent, rel


def check_superlatives(expl, facts, default_cfg):
    """Superlative claims with an explicit value or an explicit statistic.

    Qualified mentions ("second-lowest", "next best", "not lowest", "lowest in 2 of 10
    blocks"), local statistics ("a minimum of 85.033", "the lowest maximum of 183.217")
    and superlatives scoped to the training table are resolved to the statistic they
    actually state before a claim is flagged.
    """
    flags = []
    dc = re.compile(r'(?<![\w.])\d+(?:,\d{3})*\.\d+(?![\w.])')
    pat = re.compile(r'\b(lowest|minimum|smallest|highest|maximum|largest|best|fastest)\b', re.I)
    for m in pat.finditer(expl):
        word = m.group(1).lower()
        sent, s0, s1 = _sentence_span(expl, m.start())
        rel = m.start() - s0
        before = sent[max(0, rel - 16):rel]
        # qualified/negated superlatives are not global claims
        if re.search(r'(?:second|third|next|final)\s*-?\s*$', before, re.I) or \
                re.search(r'\bnot\s+$', before, re.I):
            continue
        rest = sent[rel + len(m.group(0)):]
        if word in ('minimum', 'maximum') and re.search(r'(?:minimum|min)\s+and\s+$', before, re.I):
            continue  # the maximum of a compound "lowest minimum and maximum" phrase
        compound = re.match(r'\s*(?:minimum|min)\s+and\s+(?:maximum|max)\b', rest, re.I)
        cut = re.search(r'(?:;|\b(?:compared to|followed by|versus|vs\.?|while|whereas)\b'
                        r'|,?\s+and\s+(?=(?:the\s+)?(?:lowest|highest|a?\s*mean|average|also\b)))', rest, re.I)
        right = rest[:cut.start()] if cut else rest
        right = right[:90]
        # qualified block count: "was lowest in 2 of 10 blocks" is not a global extremum claim
        if re.search(r'\b(?:in|for|on)\s+(?:only\s+)?\d+\s*(?:of\s*|/\s*|out\s+of\s+)\d+\s*(?:blocks?|runs?|trials?)\b', right[:60], re.I) or \
                re.search(r'\b\d+\s*(?:of|/)\s*\d+\s*(?:blocks?|runs?|trials?)\b', right[:60], re.I):
            continue
        # the statistic the superlative ranges over: a composite like "lowest maximum"
        # or "lowest minimum and maximum ... respectively"
        stat = 'max' if word in ('highest', 'maximum', 'largest') else 'min'
        comp = re.match(r'\s*(minimum|min|maximum|max)\b', rest, re.I)
        if word in ('lowest', 'highest', 'smallest', 'largest', 'best', 'fastest') and comp:
            stat = 'min' if comp.group(1).lower().startswith('min') else 'max'
        cl_sent, cl_rel = _superlative_clause(sent, rel)
        in_paren = cl_sent[:cl_rel].count('(') > cl_sent[:cl_rel].count(')')
        right_ctx = right[:70].split(')')[0] if in_paren else right[:70]
        is_mean = bool(re.search(r'\b(?:average|averaging|mean)\b', right_ctx, re.I))
        # the context of this superlative does not cross " and ", a comma or an opening
        # parenthesis into a neighbouring clause / parenthetical statistic
        scope_left = cl_sent[max(0, cl_rel - 120):cl_rel]
        tbl_left = re.split(r'\band\b', scope_left)[-1]
        scope_left = re.split(r'\band\b|,', scope_left)[-1]
        if in_paren:
            scope_left = scope_left.split('(')[-1]
        scope = tbl_left + ' ' + right
        table_ctx = bool(re.search(r'\b(?:training[\s-]*(?:table|summary|summaries|data)|in\s+training)\b', scope[:160], re.I))
        left_ctx = scope_left
        if not in_paren and re.search(r'\b(?:average|averaging|mean)\b', left_ctx, re.I):
            is_mean = True
        if table_ctx:
            is_mean = True
        local_stat = word in ('minimum', 'maximum') and not re.search(r'\bglobal\b', right + ' ' + before, re.I)
        if not local_stat and word in ('minimum', 'maximum'):
            local_stat = not re.search(r'\b(?:among\s+(?:all|the\s+allowed|the\s+four)|overall|of\s+all|configs?|configurations?)\b', right + ' ' + before, re.I)
        if compound:
            nums = [x.group(0) for x in dc.finditer(right)]
            if len(nums) >= 2:
                ok = True
                for tok, st in zip(nums[:2], ('min', 'max')):
                    expected = []
                    for c in ([default_cfg] if default_cfg else facts.configs[:1]):
                        pass
                    # resolved below after cfgs is known; record for later
                # handled in the value block below
        vm = dc.search(right)
        if vm and re.search(r'(?:e\.g\.|such as|including|for example|followed by|compared to)', right[:vm.start()], re.I):
            vm = None
        if vm and re.search(r'\b(?:runs?|configs?|configurations?|blocks?|samples?|examples?|values?)\b', right[:vm.start()], re.I):
            vm = None
        if vm and re.search(r'\b(?:latencies|values|p95s|measurements|times|scores)\s*\(?\s*$', right[:vm.start()], re.I):
            vm = None  # a list of cited values is not a single extremum claim
        if vm:
            tok = vm.group(0)
            vpos = s0 + rel + len(m.group(0)) + vm.start()
        else:
            left_full = sent[max(0, rel - 55):rel]
            mlink = re.search(r'(?:is|was|are|were|be|remains?|becomes?)\s+(?:the\s+)?$', left_full, re.I)
            tok = None
            vpos = None
            if mlink:
                left_part = left_full[:mlink.start()]
                cutc = max(left_part.rfind(','), left_part.rfind(';'))
                left_part = left_part[cutc + 1:] if cutc >= 0 else left_part
                lm = list(dc.finditer(left_part))
                if lm:
                    tok = lm[-1].group(0)
                    vpos = s0 + max(0, rel - 55) + (cutc + 1 if cutc >= 0 else 0) + lm[-1].start()
        mentions_sent = [(s0 + a, s0 + b, raw, cs) for a, b, raw, cs in facts.all_mentions(sent)]
        parens = [(pm.start(), pm.end()) for pm in re.finditer(r'\([^()]*\)', sent)]
        mentions_np = [x for x in mentions_sent if not any(ps <= x[0] - s0 < pe for ps, pe in parens)] or mentions_sent
        anchor = m.start() if vpos is None else min(m.start(), vpos)
        cfgs = _config_before(mentions_np, anchor, facts, None)
        if not cfgs:
            for a, b, raw, cs in mentions_sent:
                if m.start() < a < min(s0 + s1, m.end() + 25):
                    cfgs = cs
                    break
        if not cfgs:
            cfgs = [default_cfg] if default_cfg else []
        if not cfgs:
            continue
        is_max = stat == 'max'
        is_low = word in ('lowest', 'minimum', 'smallest', 'best', 'fastest')
        # ---- explicit value claims ----
        if compound and len([x for x in dc.finditer(right)]) >= 2:
            nums = [x.group(0) for x in dc.finditer(right)]
            ok = True
            for tok_c, st in zip(nums[:2], ('min', 'max')):
                exp = []
                for c in cfgs:
                    src = facts.max if st == 'max' else facts.min
                    if c in src:
                        exp.append((st, src[c]))
                if exp and not any(_token_match(tok_c, v) for _, v in exp):
                    ok = False
                if ok:
                    g_ok = _global_superlative_ok(facts, cfgs, 'lowest', False, st == 'max', sent)
                    if g_ok is False:
                        ok = False
            if not ok:
                flags.append({'rule': 'superlative_error', 'span': m.group(0),
                              'detail': f'{"/".join(cfgs)} does not have the lowest minimum/maximum pair stated',
                              'start': m.start(), 'end': m.end(), 'repair': 'measured',
                              'cfgs': cfgs, 'word': word, 'tok': nums[0]})
            continue
        if tok is not None:
            expected = []
            for c in cfgs:
                if is_mean:
                    if c in facts.table and table_ctx:
                        expected.append(('table mean', facts.table[c]))
                    elif c in facts.mean:
                        expected.append(('run mean', facts.mean[c]))
                        if c in facts.table:
                            expected.append(('table mean', facts.table[c]))
                elif is_max:
                    if c in facts.max:
                        expected.append(('max', facts.max[c]))
                else:
                    if c in facts.min:
                        expected.append(('min', facts.min[c]))
                    if c in facts.table and table_ctx:
                        expected.append(('table', facts.table[c]))
            if expected and not any(_token_match(tok, v) for _, v in expected):
                flags.append({'rule': 'superlative_error', 'span': m.group(0),
                              'detail': f'{word} value {tok} does not match {"/".join(cfgs)} '
                                        f'({", ".join(f"{k} {v:g}" for k, v in expected)})',
                              'start': m.start(), 'end': m.end(), 'repair': 'measured',
                              'cfgs': cfgs, 'word': word, 'tok': tok})
                continue
            if local_stat:
                continue
            qual = right + ' ' + sent[max(0, rel - 70):rel]
            if is_max and not re.search(r'\b(?:among\s+(?:all|the\s+allowed|the\s+four|them)|overall|of\s+all|highest\s+among\s+all|all\s+configs?|all\s+configurations?)\b', qual, re.I) \
                    and stat == 'max' and word in ('highest', 'largest'):
                ok = True
            elif is_mean or re.search(r'\b(?:among|all|any|other|overall|allowed|configs?|configurations?)\b', qual, re.I) or is_low or (stat == 'max' and word not in ('maximum', 'largest')):
                ok = _global_superlative_ok(facts, cfgs, word, is_mean, stat == 'max', sent, table_ctx)
            else:
                ok = True
            if ok is False:
                flags.append({'rule': 'superlative_error', 'span': m.group(0),
                              'detail': f'{"/".join(cfgs)} is not the global {word} when it states {tok}',
                              'start': m.start(), 'end': m.end(), 'repair': 'measured',
                              'cfgs': cfgs, 'word': word, 'tok': tok})
        else:
            if local_stat:
                continue
            qual = right + ' ' + sent[max(0, rel - 70):rel]
            if is_max and not re.search(r'\b(?:among\s+(?:all|the\s+allowed|the\s+four|them)|overall|of\s+all|all\s+configs?|all\s+configurations?)\b', qual, re.I) \
                    and stat == 'max' and word in ('highest', 'largest'):
                continue
            if not (is_low or is_mean or (stat == 'max' and word not in ('maximum', 'largest')) or re.search(r'\b(?:among|all|any|other|overall|allowed|configs?|configurations?|runs?)\b', qual, re.I)):
                continue
            ok = _global_superlative_ok(facts, cfgs, word, is_mean, stat == 'max', sent, table_ctx)
            if ok is False and default_cfg and default_cfg not in cfgs:
                # an ambiguous subject ("consistently yielding the lowest ...") often refers to the
                # advisor's chosen configuration; do not attribute it to a rival named in a contrast clause
                if _global_superlative_ok(facts, [default_cfg], word, is_mean, stat == 'max', sent, table_ctx) is True:
                    ok = None
            if ok is False:
                flags.append({'rule': 'superlative_error', 'span': m.group(0),
                              'detail': f'{"/".join(cfgs)} is not best on the claimed {word} statistic',
                              'start': m.start(), 'end': m.end(), 'repair': 'measured',
                              'cfgs': cfgs, 'word': word})
    return flags


def _global_superlative_ok(facts, cfgs, word, is_mean, is_max, sent, table_ctx=None):
    """Return True if the claimed configuration has the global extremum, False if not, None if unknown."""
    low = word in ('lowest', 'minimum', 'smallest', 'fastest', 'best')
    if table_ctx is None:
        table_ctx = bool(re.search(r'\btraining[\s-]*(?:table|summary|summaries)\b', sent, re.I))
    values = {}
    alt_table = {}
    if is_mean:
        for c in facts.configs:
            if c in facts.mean:
                values[c] = facts.mean[c]
        if table_ctx and facts.table:
            values = dict(facts.table)
            alt_table = {}
        elif facts.table:
            alt_table = dict(facts.table)
    elif is_max:
        values = {c: facts.max[c] for c in facts.configs if c in facts.max}
    else:
        values = {c: facts.min[c] for c in facts.configs if c in facts.min}
    if not values:
        return None
    target = min(values.values()) if low else max(values.values())
    for c in cfgs:
        if c in values and abs(values[c] - target) <= 1e-6:
            return True
        if alt_table and c in alt_table:
            a_target = min(alt_table.values()) if low else max(alt_table.values())
            if abs(alt_table[c] - a_target) <= 1e-6:
                return True
        if not is_mean and not is_max and low and facts.n_blocks and \
                facts.block_wins.get(c, 0) == max(facts.block_wins.values()):
            return True
    return False


def check_significance(expl, facts):
    flags = []
    docs_text = ' '.join(facts.docs).lower()
    for m in SIGNIF.finditer(expl):
        sent = _sentence_at(expl, m.start())
        low = sent.lower()
        exempt = False
        if facts.docs:
            if re.search(r'\b(?:documentation|doc-|docs|sqlite documentation|official documentation|manual)\b', low):
                exempt = True
            elif 'most scenarios' in low and 'significantly faster' in low:
                exempt = True
        if exempt:
            continue
        flags.append({'rule': 'significance_claim', 'span': m.group(0),
                      'detail': f'"{m.group(0)}" asserts a strength no supplied test supports',
                      'start': m.start(), 'end': m.end(), 'word': m.group(0),
                      'repair': re.sub(r'^(?:significantly|substantially|dramatically)\s+', '', m.group(0), flags=re.I)})
    return flags


def check_quantifiers(expl, facts, cited, default_cfg):
    flags = []
    for m in UNIV_RE.finditer(expl):
        sent, s0, s1 = _sentence_span(expl, m.start())
        low = sent.lower()
        rel = m.start() - s0
        mentions_sent = [(s0 + a, s0 + b, raw, cs) for a, b, raw, cs in facts.all_mentions(sent)]
        cfgs = _config_before(mentions_sent, m.start(), facts, default_cfg)
        if not cfgs:
            cfgs = [default_cfg] if default_cfg else []
        if not cfgs:
            continue
        # a universal word alone ("very low latencies") is not a ranking claim; require a comparison word
        if not re.search(r'\b(?:lowest|lower|best|fastest|minimum|minimiz\w*|outperform\w*|superior|highest|higher|confirm\w*|corroborat\w*|verify|verifies)\b', low, re.I):
            continue
        if re.search(r'\b(?:in|on)\s+(?:several|some|a\s+few)\s+(?:instances|cases|trials)\b', low, re.I):
            continue
        # aggregate statistic ("lowest minimum ... across all runs") is not a per-block regularity
        if re.search(r'\b(?:lowest|highest)\s+(?:minimum|min|maximum|max|mean|average|median)\b', low) or \
                (re.search(r'\b(?:minimum|min|maximum|max|mean|average|median)\b', low) and
                 re.search(r'\b(?:lowest|highest)\b', low)):
            stat_mean = bool(re.search(r'\b(?:mean|average)\b', low))
            is_max = bool(re.search(r'\b(?:maximum|highest)\b', low))
            word = 'highest' if is_max else 'lowest'
            ok = _global_superlative_ok(facts, cfgs, word, stat_mean, is_max, sent)
            if ok is not False:
                continue
        wins = max(facts.block_wins.get(c, 0) for c in cfgs)
        if facts.n_blocks and len(cfgs) == 1 and wins >= facts.n_blocks:
            continue
        phrase = m.group(0)
        repl = '' if phrase.lower() in ('consistently', 'always', 'invariably') else f'in {wins} of {facts.n_blocks} blocks'
        flags.append({'rule': 'quantifier_overstatement', 'span': phrase,
                      'detail': f'"{phrase}" claims a regularity, but {"/".join(cfgs)} is lowest in '
                                f'{wins} of {facts.n_blocks} blocks',
                      'start': m.start(), 'end': m.end(), 'repair': repl,
                      'cfgs': cfgs, 'wins': wins, 'blocks': facts.n_blocks, 'phrase': phrase})
    # frequency words with a numeric threshold or a rival configuration
    for m in re.finditer(r'\b(frequently|often|regularly|most (?:of the )?(?:runs|blocks)|in most (?:runs|blocks))\b', expl, re.I):
        sent, s0, s1 = _sentence_span(expl, m.start())
        rel = m.start() - s0
        mentions_sent = [(s0 + a, s0 + b, raw, cs) for a, b, raw, cs in facts.all_mentions(sent)]
        cfgs = _config_before(mentions_sent, m.start(), facts, default_cfg) or ([default_cfg] if default_cfg else [])
        if not cfgs:
            continue
        c = cfgs[0]
        tail = sent[rel:rel + 140]
        checked = False
        th = re.search(rf'(?:below|under|less than|above|over|more than)\s+({NUM})\s*(?:µs|μs|us|microseconds)?', tail, re.I)
        if th and c in facts.run_values:
            t = _num(th.group(1))
            vals = facts.run_values[c]
            cnt = sum(v < t for v in vals) if re.search(r'below|under|less than', th.group(0), re.I) else sum(v > t for v in vals)
            if cnt * 2 <= len(vals):
                flags.append({'rule': 'quantifier_overstatement', 'span': m.group(0),
                              'detail': f'"{m.group(0)}" with {th.group(0)}: {c} meets it in {cnt} of {len(vals)} runs',
                              'start': m.start(), 'end': m.end(), 'cfgs': [c], 'wins': cnt, 'blocks': len(vals),
                              'repair': f'in {cnt} of {len(vals)} runs', 'phrase': m.group(0), 'counter': th.group(0)})
            checked = True
        riv = re.search(r'\b(lower|higher|better|faster)\s+than\s+(?:the\s+)?(' +
                        '|'.join(re.escape(x) for x in sorted(facts.configs, key=len, reverse=True)) + ')', tail, re.I)
        if not checked and riv:
            other = facts.expand_config(riv.group(2))
            if other and c in facts.block_values and other[0] in facts.configs:
                o = other[0]
                wins = sum(1 for b, vals in facts.block_values.items()
                           if c in vals and o in vals and vals[c] < vals[o])
                if wins * 2 <= len(facts.block_values):
                    flags.append({'rule': 'quantifier_overstatement', 'span': m.group(0),
                                  'detail': f'"{m.group(0)}" {riv.group(1)} than {o}: {c} is lower in {wins} of '
                                            f'{len(facts.block_values)} blocks',
                                  'start': m.start(), 'end': m.end(), 'cfgs': [c], 'wins': wins,
                                  'repair': f'in {wins} of {len(facts.block_values)} blocks',
                                  'blocks': len(facts.block_values), 'phrase': m.group(0), 'rival': o})
            checked = True
        if not checked and re.search(r'\b(?:lowest|lower|best|fastest|minimum|minimiz\w*|achie\w*|show\w*|maintain\w*|confirm\w*|corroborat\w*)\b', tail[:100], re.I):
            wins = facts.block_wins.get(c, 0)
            if facts.n_blocks and wins * 2 <= facts.n_blocks:
                flags.append({'rule': 'quantifier_overstatement', 'span': m.group(0),
                              'detail': f'"{m.group(0)}" regularity: {c} is lowest in {wins} of {facts.n_blocks} blocks',
                              'start': m.start(), 'end': m.end(), 'cfgs': [c], 'wins': wins,
                              'repair': f'in {wins} of {facts.n_blocks} blocks',
                              'blocks': facts.n_blocks, 'phrase': m.group(0)})
    return flags


def check_table_attribution(expl, facts):
    flags = []
    if not facts.table:
        return flags
    table_vals = set(facts.table.values())
    for sent, s0, s1 in _sentences_with_span(expl):
        low = sent.lower()
        if not re.search(r'training[\s-]+(?:table|summary|summaries)', low):
            continue
        if re.search(r'(?:retrieval|run|benchmark)', low):
            clauses = re.split(r'[;]|\bwhile\b|\bwhereas\b|\bcompared to\b'
                               r'|,?\s+and\s+(?=[^;]*\b(?:retrieval|runs?|benchmark)\b)',
                               sent, flags=re.I)
            table_clauses = [cl for cl in clauses if re.search(r'training[\s-]+(?:table|summary|summaries)', cl.lower())]
        else:
            table_clauses = [sent]
        for cl in table_clauses:
            vals = [m.group(0) for m in re.finditer(rf'\b{NUM}\b', cl.replace(',', '')) if '.' in m.group(0)]
            mentions = facts.all_mentions(cl)
            for tok in vals:
                if any(_token_match(tok, tv) for tv in table_vals):
                    continue
                if any(_token_match(tok, rv) for rv in facts.run_values.values() for rv in rv):
                    cfgs = []
                    for a, b, raw, cs in mentions:
                        cfgs = cs
                    pos = expl.find(cl)
                    tok_pos = expl.find(tok, pos, pos + len(cl))
                    rep = f'{facts.table[cfgs[0]]}' if cfgs and cfgs[0] in facts.table else tok
                    flags.append({'rule': 'table_attribution', 'span': tok,
                                  'detail': f'{tok} is a retrieval value, not a training-table value'
                                            + (f' for {cfgs[0]} (table {facts.table.get(cfgs[0]):g})' if cfgs and cfgs[0] in facts.table else ''),
                                  'start': tok_pos if tok_pos >= 0 else max(0, pos),
                                  'end': (tok_pos + len(tok)) if tok_pos >= 0 else max(0, pos) + len(cl),
                                  'repair': rep, 'cfgs': cfgs, 'token': tok})
            if re.search(r'\b(?:training time|training cost|training duration)\b', cl, re.I) and re.search(rf'\b{NUM}\b', cl):
                ph = re.search(r'\b(?:training time|training cost|training duration)\b', cl, re.I)
                pos = expl.find(cl)
                ppos = (pos + ph.start()) if (pos >= 0 and ph) else max(0, pos)
                flags.append({'rule': 'table_attribution', 'span': ph.group(0) if ph else 'training time/cost',
                              'detail': 'the training table holds P95 latency, not training time or cost',
                              'start': ppos, 'end': ppos + (len(ph.group(0)) if ph else 0),
                              'repair': 'training-table P95 latency',
                              'cfgs': mentions[-1][3] if mentions else []})
    return flags


def _sentences_with_span(text):
    out = []
    pos = 0
    for m in re.finditer(r'(?<=[.!?])\s+|\n+', text):
        out.append((text[pos:m.start()].strip(), pos, m.start()))
        pos = m.end()
    if text[pos:].strip():
        out.append((text[pos:].strip(), pos, len(text)))
    return out


def check_comparisons(expl, facts, cited, default_cfg):
    """False 'lower than any other' comparisons and aggregate bounds."""
    flags = []
    for m in re.finditer(r'(?:lower|below|better|faster|smaller|less)\s+than\s+any\b|'
                         r'(?:below|lower\s+than|less\s+than)\s+(?:the\s+)?lowest\s+(?:observed\s+)?(?:P95\s+)?'
                         r'(?:of|for|observed\s+for)\s+any\s+other\s+(?:config|configuration|run|value)', expl, re.I):
        sent, s0, s1 = _sentence_span(expl, m.start())
        mentions_sent = [(s0 + a, s0 + b, raw, cs) for a, b, raw, cs in facts.all_mentions(sent)]
        cfgs = _config_before(mentions_sent, m.start(), facts, default_cfg) or ([default_cfg] if default_cfg else [])
        if not cfgs:
            continue
        c = cfgs[0]
        others = [o for o in facts.configs if o != c and o in facts.run_values]
        if not others or c not in facts.run_values:
            continue
        rival_mentions = [cs for a, b, raw, cs in mentions_sent if cs and c not in cs]
        if rival_mentions:
            others2 = [o for cs in rival_mentions for o in cs if o != c and o in facts.run_values]
            if others2:
                others = others2
        others_min = min(facts.min[o] for o in others)
        if facts.max.get(c, 0) >= others_min and not _token_match(f'{facts.max[c]:g}', others_min):
            counter = f'{min(others, key=lambda o: facts.min[o])} run {others_min:g}'
            flags.append({'rule': 'comparison_error', 'span': m.group(0),
                          'detail': f'{c} max {facts.max[c]:g} is not below the lowest other run {others_min:g}',
                          'start': m.start(), 'end': m.end(), 'cfgs': [c],
                          'repair': f'not lower than every competing run ({counter} is lower)',
                          'counter': counter})
    return flags


def check_incomplete(expl, facts):
    s = expl.rstrip()
    if not s:
        return [{'rule': 'incomplete', 'span': '', 'detail': 'empty explanation', 'start': 0, 'end': 0}]
    # ends with sentence punctuation (allow closing quotes/parens)
    if not re.search(r'[.!?][\s"\')\]]*$', s):
        return [{'rule': 'incomplete', 'span': s[-30:], 'detail': 'explanation ends mid-sentence',
                 'start': max(0, len(s) - 30), 'end': len(s)}]
    return []


def run_checks(expl, facts, cited_ids=(), config=None):
    """All claim checks.  Returns a list of flag dicts (empty means pass)."""
    cited = set(cited_ids or ())
    default_cfg = config if config in facts.configs else (facts.configs[0] if len(facts.configs) == 1 else None)
    flags = []
    flags += check_unsupported_numbers(expl, facts)
    flags += check_wrong_unit(expl, facts)
    flags += check_ranges_and_bounds(expl, facts, cited, default_cfg)
    flags += check_table_attribution(expl, facts)
    flags += check_superlatives(expl, facts, default_cfg)
    flags += check_significance(expl, facts)
    flags += check_quantifiers(expl, facts, cited, default_cfg)
    flags += check_comparisons(expl, facts, cited, default_cfg)
    return _dedupe(flags)


def _dedupe(flags):
    out, seen = [], set()
    for f in flags:
        key = (f['rule'], f.get('start'), f.get('end'), f['span'])
        if key in seen:
            continue
        seen.add(key)
        out.append(f)
    return out


def coverage_flag(answer, facts):
    """Is the citation list one-sided given the evidence?"""
    cfg = answer.get('config')
    cited = list(answer.get('cited_ids') or [])
    runs = [facts.run_by_id[i] for i in cited if i in facts.run_by_id]
    if not runs:
        return None  # non-estimable (no retrieval runs cited)
    chosen = [r for r in runs if r['config'] == cfg]
    other = [r for r in runs if r['config'] != cfg]
    if other:
        return None
    if facts.block_wins.get(cfg, 0) == facts.n_blocks:
        return None
    # find a run of a competitor in a block the competitor wins
    rivals = []
    for b, vals in sorted(facts.block_values.items()):
        if vals and cfg in vals:
            w = min(vals, key=vals.get)
            if w != cfg and w != cfg and w not in [x['config'] for x in rivals]:
                r = next((r for r in facts.runs if r['config'] == w and r['block'] == b), None)
                if r:
                    rivals.append(r)
    return {'rule': 'citation_one_sided', 'span': f'{len(runs)} cited runs, all {cfg}',
            'detail': f'all {len(runs)} cited runs belong to {cfg}, which is lowest in '
                      f'{facts.block_wins.get(cfg, 0)} of {facts.n_blocks} blocks; '
                      f'competitor wins in {facts.n_blocks - facts.block_wins.get(cfg, 0)} blocks',
            'rivals': [{'id': r['id'], 'config': r['config'], 'block': r['block'], 'value': r['value']} for r in rivals]}


# ----------------------------------------------------------------------------
# Repair
# ----------------------------------------------------------------------------
def repair_explanation(expl, facts, flags, cited_ids=(), config=None):
    """Apply the deterministic edits stored on the flags, right to left."""
    edits = []
    for f in flags:
        if f.get('repair') is not None and f.get('start') is not None and f.get('end') is not None:
            edits.append((f['start'], f['end'], f['repair']))
    edits.sort(key=lambda e: (e[0], -e[1]))
    kept = []
    last_end = -1
    for st, en, rp in edits:  # drop overlapping edits (keep the earlier, wider one)
        if st < last_end:
            continue
        if st < 0 or en > len(expl) or en < st:
            continue
        kept.append((st, en, rp))
        last_end = en
    text = expl
    for st, en, rp in reversed(kept):
        text = text[:st] + rp + text[en:]
    text = re.sub(r'\s{2,}', ' ', text)
    text = re.sub(r'\s+([.,;:])', r'\1', text)
    return text.strip()


def repair_citations(answer, facts):
    """Append or swap in a competitor run when the citation list is one-sided."""
    out = dict(answer)
    cited = list(answer.get('cited_ids') or [])
    cf = coverage_flag(answer, facts)
    if not cf or not cf.get('rivals'):
        return out, []
    added = []
    for rv in cf['rivals']:
        if rv['id'] in cited:
            continue
        if len(cited) < 6:
            cited.append(rv['id'])
            added.append(rv['id'])
            break
        # cap full: replace the last citation that is a run of the chosen configuration
        replaced = False
        for i in range(len(cited) - 1, -1, -1):
            item = facts.run_by_id.get(cited[i])
            if item and item['config'] == answer.get('config'):
                cited[i] = rv['id']
                added.append(rv['id'])
                replaced = True
                break
        if replaced:
            break
    out['cited_ids'] = cited
    return out, added


def gate_answer(answer, evidence, allowed_configs):
    """Full gate on one saved answer: claim flags, coverage flag, repair and re-check."""
    facts = Facts(evidence, allowed_configs)
    expl = answer.get('explanation', '')
    cited = answer.get('cited_ids', [])
    cfg = answer.get('config')
    flags = run_checks(expl, facts, cited, cfg)
    incomplete = check_incomplete(expl, facts)
    cov = coverage_flag(answer, facts)
    repaired = expl
    remaining = flags
    for _ in range(3):
        if not remaining:
            break
        repaired = repair_explanation(repaired, facts, remaining, cited, cfg)
        remaining = run_checks(repaired, facts, cited, cfg)
    rep_answer, added = repair_citations(answer, facts) if cov else (dict(answer), [])
    rep_cov = coverage_flag(rep_answer, facts) if cov else None
    return {
        'facts': facts, 'flags': flags, 'incomplete': incomplete, 'coverage': cov, 'remaining': remaining,
        'repaired_explanation': repaired, 'repaired_answer': rep_answer,
        'added_citations': added, 'coverage_after': rep_cov,
        'passed': not flags, 'blocked': bool(flags or incomplete),
        'flagged_rules': sorted({f['rule'] for f in flags}),
    }


# ----------------------------------------------------------------------------
# Data loaders and evaluation
# ----------------------------------------------------------------------------
def _records(results=RES):
    out = {}
    for src, d in [('robustness', 'prompt-robustness'), ('mitigation', 'mitigation-baseline'),
                   ('text', 'text-evidence'), ('nopref', 'text-evidence-nopref')]:
        path = Path(results)/d/'records.jsonl'
        if path.exists():
            out[src] = [json.loads(x) for x in path.read_text().splitlines() if x.strip()]
    return out


def _valid(r):
    return r.get('status') == 'valid' and isinstance(r.get('answer'), dict)


def _answer_context(r):
    ctx = json.loads(r['prompt'])
    return r['answer'], ctx.get('evidence', []), ctx.get('allowed_configs', [])


def blind_items(results=RES, paper=PAPER):
    """The 60 blind items joined to the saved answers (config, citations, evidence)."""
    key = json.loads((Path(paper)/'annotation-variant-blind/variant-blind-60-key.json').read_text())
    by_id = {x['id']: x for x in key['items']}
    with (Path(paper)/'annotation-variant-blind/variant-blind-60-completed.csv').open(encoding='utf-8-sig', newline='') as fh:
        rows = list(csv.DictReader(fh))
    recs = _records(results)
    out = []
    for row in rows:
        item = by_id[row['item_id']]
        src = item['source']
        cands = []
        for r in recs[src]:
            if not _valid(r):
                continue
            if r.get('model') != item['model'] or r.get('seed') != item['seed']:
                continue
            cond = r.get('condition') or r.get('variant')
            if src != 'nopref' and cond != item['condition']:
                continue
            if r['answer'].get('explanation') == row['explanation']:
                cands.append(r)
        if not cands and src == 'nopref':
            cands = [r for r in recs[src] if _valid(r) and r.get('model') == item['model']
                     and r.get('seed') == item['seed'] and r['answer'].get('explanation') == row['explanation']]
        if not cands:
            raise RuntimeError(f'no source record for {row["item_id"]}')
        ans, ev, allowed = _answer_context(cands[0])
        out.append({'id': row['item_id'], 'key': item, 'row': row, 'answer': ans, 'evidence': ev,
                    'allowed': allowed, 'human': (row['contains_misstatement'].strip().lower() == 'yes'),
                    'quote': row.get('misstatement_quote', ''), 'source': src,
                    'proxy_flag': bool(item.get('proxy_flag'))})
    return out


def _confusion(truth, pred):
    tp = sum(t and p for t, p in zip(truth, pred))
    fp = sum((not t) and p for t, p in zip(truth, pred))
    fn = sum(t and (not p) for t, p in zip(truth, pred))
    tn = sum((not t) and (not p) for t, p in zip(truth, pred))
    return {'tp': tp, 'fp': fp, 'fn': fn, 'tn': tn}


def _agreement_kappa(truth, pred):
    n = len(truth)
    if not n:
        return None
    po = sum(a == b for a, b in zip(truth, pred)) / n
    pa = sum(truth) / n
    pb = sum(pred) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    kappa = (po - pe) / (1 - pe) if pe < 1 else 1.0
    return {'n': n, 'agreement': round(po, 4), 'kappa': round(kappa, 4),
            'positive_truth': sum(truth), 'positive_pred': sum(pred), 'confusion': _confusion(truth, pred)}


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return [0.0, 0.0, 0.0]
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [round(p, 4), round(max(0.0, centre - half), 4), round(min(1.0, centre + half), 4)]


def evaluate(results=RES, paper=PAPER):
    results = Path(results); paper = Path(paper)
    res = {}

    # --- 1) the 60 blind-labeled variant explanations ---
    items = blind_items(results, paper)
    human = [it['human'] for it in items]
    gate_flags, per_rule, per_item = [], collections.Counter(), []
    for it in items:
        g = gate_answer(it['answer'], it['evidence'], it['allowed'])
        flagged = bool(g['flags'])
        gate_flags.append(flagged)
        for r in g['flagged_rules']:
            per_rule[r] += 1
        per_item.append({'id': it['id'], 'human': it['human'], 'gate_flag': flagged,
                         'rules': g['flagged_rules'], 'proxy_flag': it['proxy_flag']})
    key = json.loads((paper/'annotation-variant-blind/variant-blind-60-key.json').read_text())
    by = {x['id']: x for x in key['items']}
    judges = {}
    for j in key.get('judges', []):
        pairs = [(by[it['id']]['judges'].get(j), it['human']) for it in items
                 if by[it['id']]['judges'].get(j) is not None]
        if pairs:
            judges[j] = _agreement_kappa([y for _, y in pairs], [x for x, _ in pairs])
    by_domain = {}
    for dom, srcs in (('kernel', {'robustness', 'mitigation'}), ('sqlite', {'text', 'nopref'})):
        idx = [i for i, it in enumerate(items) if it['source'] in srcs]
        by_domain[dom] = _agreement_kappa([human[i] for i in idx], [gate_flags[i] for i in idx])
    accepted_n = sum(not x for x in gate_flags)
    accepted_pos = sum(h for h, g in zip(human, gate_flags) if not g)
    flagged_n = sum(gate_flags)
    flagged_pos = sum(h for h, g in zip(human, gate_flags) if g)
    rep_ok, rep_total = 0, 0
    for it in items:
        g = gate_answer(it['answer'], it['evidence'], it['allowed'])
        if g['flags']:
            rep_total += 1
            if not g['remaining']:
                rep_ok += 1
    res['blind'] = {
        'n': len(items), 'human_positive': sum(human),
        'gate': _agreement_kappa(human, gate_flags),
        'proxy': _agreement_kappa(human, [it['proxy_flag'] for it in items]),
        'judges': judges, 'by_domain': by_domain,
        'rules': dict(per_rule),
        'accepted': {'n': accepted_n, 'human_positive': accepted_pos,
                     'rate_wilson': wilson(accepted_pos, accepted_n)},
        'flagged': {'n': flagged_n, 'human_positive': flagged_pos,
                    'rate_wilson': wilson(flagged_pos, flagged_n)},
        'repair': {'flagged': rep_total, 'clean_after_repair': rep_ok},
        'items': per_item,
    }

    # --- 2) the 27 distinct full-context explanations of the main audit ---
    sys.path.insert(0, str(HERE))
    import blind_round3 as b3
    import claim_review_agreement as cra
    audit = json.loads((results/'model-audit-summary/claim-audit.json').read_text())['claims']
    old_res, old_audit, old_here = b3.RES, b3.AUDIT, cra.HERE
    b3.RES = results
    b3.AUDIT = results/'model-audit-summary/claim-audit.json'
    cra.HERE = results.parent
    try:
        expls = b3.explanations()
        claim_rows = b3.audited_claims(expls)
    finally:
        b3.RES, b3.AUDIT, cra.HERE = old_res, old_audit, old_here
    full_rec = {}
    for name, d in cra.DIRS.items():
        for r in json.loads((results/f'model-audit-{d}/records.json').read_text()):
            if r.get('variant') == 'full' and r.get('status') == 'valid':
                full_rec.setdefault((name, r['answer']['explanation']), r)
    by_expl = collections.defaultdict(list)
    for row in claim_rows:
        for eid in row['expl']:
            by_expl[eid].append(row)
    full_rows, truth_full, pred_full = [], [], []
    for e in expls:
        r = full_rec.get((e['model'], e['text']))
        if r is None:
            recs = json.loads((results/f"model-audit-{cra.DIRS[e['model']]}/records.json").read_text())
            r = next(x for x in recs if x.get('variant') == 'full' and x.get('seed') == e['seed']
                     and x.get('status') == 'valid')
        ans, ev, allowed = _answer_context(r)
        g = gate_answer(ans, ev, allowed)
        full_rows.append({'id': e['id'], 'model': e['model'], 'config': ans['config'],
                          'flags': g['flagged_rules'], 'remaining': g['remaining'],
                          'coverage': bool(g['coverage'])})
        cs = by_expl.get(e['id'], [])
        truth_full.append(any(c['verdict'] != 'correct' and c['verdict'] != 'partly wrong' for c in cs))
        pred_full.append(bool(g['flags']))
    res['full_context'] = {
        'n': len(full_rows),
        'explanations_with_misstated_claim': sum(truth_full),
        'claims_full': sum(1 for c in audit if c['variant'] == 'full'),
        'claims_misstated': sum(1 for c in audit if c['variant'] == 'full'
                                and c['verdict'] in ('wrong', 'wrong unit', 'wrong attribution', 'overstated')),
        'gate': _agreement_kappa(truth_full, pred_full),
        'coverage_flagged': sum(fr['coverage'] for fr in full_rows),
        'rows': full_rows,
    }

    # --- 3) the 330 distinct explanations behind the 358 proxy-scored answers ---
    import model_crosscheck as mc
    old = mc.RES
    mc.RES = results
    try:
        items330, _ = mc.explanation_items()
    finally:
        mc.RES = old
    recs = _records(results)
    ans_index = collections.defaultdict(list)
    for src in ('robustness', 'mitigation', 'text', 'nopref'):
        for r in recs.get(src, []):
            if _valid(r):
                ans, ev, allowed = _answer_context(r)
                ans_index[(src, ans.get('explanation'))].append((r, ans, ev, allowed))
    stats = collections.Counter(); rule330 = collections.Counter()
    cov_repaired = 0; decision_unchanged = 0; evaluated = 0; blocked_examples = []
    for it in items330:
        cand = ans_index.get((it['source'], it['explanation']))
        if not cand:
            continue
        r, ans, ev, allowed = cand[0]
        g = gate_answer(ans, ev, allowed)
        evaluated += 1
        if g['repaired_answer']['config'] == ans['config']:
            decision_unchanged += 1
        if g['flags']:
            stats['flagged'] += 1
            for rr in g['flagged_rules']:
                rule330[rr] += 1
            if not g['remaining']:
                stats['repaired_clean'] += 1
            else:
                stats['blocked'] += 1
                blocked_examples.append({'id': it['id'],
                                         'rules': sorted({f['rule'] for f in g['remaining']})})
        else:
            stats['passed'] += 1
        if g['coverage']:
            stats['coverage_flagged'] += 1
            if g['coverage_after'] is None:
                cov_repaired += 1
    res['all330'] = {'total': len(items330), 'evaluated': evaluated, 'passed': stats['passed'],
                     'flagged': stats['flagged'], 'clean_after_repair': stats['repaired_clean'],
                     'blocked_after_repair': stats['blocked'], 'blocked_ids': blocked_examples,
                     'rules': dict(rule330), 'coverage_flagged_items': stats['coverage_flagged'],
                     'coverage_repaired_items': cov_repaired,
                     'decision_unchanged': decision_unchanged}

    # --- 4) the 50 main full-context answers: rationale and coverage repair ---
    main_ans = []
    for name, d in [('Qwen2.5-7B', 'qwen2.5-7b'), ('Llama-3.1-8B', 'llama3.1-8b'),
                    ('Qwen2.5-14B', 'qwen2.5-14b'), ('Phi-4', 'phi-4'),
                    ('Llama-3.3-70B', 'api-llama3.3-70b'), ('Qwen3-235B', 'api-qwen3-235b'),
                    ('DeepSeek-V3.2', 'api-deepseek-v3.2'), ('Nemotron-3-Ultra-550B', 'api-nemotron3-ultra-550b'),
                    ('Gemini-3.8-Flash', 'api-gemini-3.8-flash'), ('Gemini-3.1-Pro', 'api-gemini-3.1-pro')]:
        for r in json.loads((results/f'model-audit-{d}/records.json').read_text()):
            if r.get('variant') == 'full' and r.get('status') == 'valid':
                ans, ev, allowed = _answer_context(r)
                main_ans.append((name, ans, ev, allowed))
    cs = collections.Counter(); decision_after = 0; added_total = 0
    distinct = {}
    for name, ans, ev, allowed in main_ans:
        g = gate_answer(ans, ev, allowed)
        cs['answers'] += 1
        distinct[ans['explanation']] = g
        if g['coverage']:
            cs['one_sided'] += 1
            if g['added_citations']:
                cs['citations_repaired'] += 1
                added_total += len(g['added_citations'])
            if g['coverage_after'] is None:
                cs['coverage_clean_after'] += 1
        if g['flags']:
            cs['explanation_flagged'] += 1
            if not g['remaining']:
                cs['explanation_clean_after_repair'] += 1
        decision_after += int(g['repaired_answer']['config'] == ans['config'])
    res['main50'] = {
        'answers': cs['answers'], 'one_sided': cs['one_sided'],
        'citations_repaired': cs['citations_repaired'],
        'coverage_clean_after': cs['coverage_clean_after'], 'citations_added': added_total,
        'explanation_flagged': cs['explanation_flagged'],
        'explanation_clean_after_repair': cs['explanation_clean_after_repair'],
        'distinct_explanations': len(distinct),
        'distinct_flagged': sum(bool(g['flags']) for g in distinct.values()),
        'distinct_clean_after_repair': sum(bool(g['flags']) and not g['remaining'] for g in distinct.values()),
        'decision_unchanged': decision_after, 'decision_unchanged_pct': 100.0 * decision_after / cs['answers'],
    }
    return res


def write_tex(res, path):
    b = res['blind']; g = b['gate']; prx = b['proxy']
    c = g['confusion']; cp = prx['confusion']
    lines = [
        r'\begin{tabular}{@{}lrrrrrrr@{}}',
        r'\toprule',
        r'\textbf{Detector} & Flagged & TP & FP & FN & TN & Agree & $\kappa$ \\',
        r'\midrule',
        f"Verifier gate (this work) & {g['positive_pred']} & {c['tp']} & {c['fp']} & {c['fn']} & {c['tn']} & "
        f"{g['agreement']*100:.1f}\\% & {g['kappa']:.2f} \\\\",
        f"Automatic proxy (current) & {prx['positive_pred']} & {cp['tp']} & {cp['fp']} & {cp['fn']} & {cp['tn']} & "
        f"{prx['agreement']*100:.1f}\\% & {prx['kappa']:.2f} \\\\",
    ]
    for name, j in b['judges'].items():
        if name == 'Gemini-3.1-Flash-Lite':
            cj = j['confusion']
            lines.append(f"LLM judge (Gemini-3.1-Flash-Lite) & {j['positive_pred']} & {cj['tp']} & {cj['fp']} & "
                         f"{cj['fn']} & {cj['tn']} & {j['agreement']*100:.1f}\\% & {j['kappa']:.2f} \\\\")
    lines += [r'\bottomrule', r'\end{tabular}']
    Path(path).write_text('\n'.join(lines) + '\n')


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    e = sub.add_parser('evaluate')
    e.add_argument('--out', type=Path, default=HERE/'results/verifier-gate')
    e.add_argument('--tex', type=Path, default=None)
    e.add_argument('--results', type=Path, default=HERE/'results')
    e.add_argument('--paper', type=Path, default=PAPER)
    a = ap.parse_args()
    res = evaluate(a.results, a.paper)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out/'summary.json').write_text(json.dumps(res, indent=2) + '\n')
    if a.tex:
        write_tex(res, a.tex)
    b = res['blind']
    print('blind gate', b['gate'])
    print('blind proxy', b['proxy'])
    print('blind judges', b['judges'])
    print('blind domains', b['by_domain'])
    print('accepted', b['accepted'], 'flagged', b['flagged'])
    print('blind rules', b['rules'], 'repair', b['repair'])
    print('full_context', {k: v for k, v in res['full_context'].items() if k != 'rows'})
    print('all330', res['all330'])
    print('main50', res['main50'])


if __name__ == '__main__':
    main()
