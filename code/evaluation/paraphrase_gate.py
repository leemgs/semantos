#!/usr/bin/env python3
"""Paraphrase-robust structural layer for the deterministic claim-to-evidence gate.

The frozen literal gate (``verifier_gate.py``) is imported unchanged and never
edited.  This module adds a *structural* layer that maps a sentence to a
configuration-anchored claim graph over the same frozen evidence: it normalises
surface forms (units, synonyms, morphology), aligns numeric anchors and
configuration mentions, and resolves each claim to the statistic it actually
states before judging it against the evidence.  Three claim classes that the
literal patterns miss or over-flag are the target:

* universal comparisons phrased with an intervening noun (``X has a lower P95
  latency than any other configuration``) -- the literal pattern only matches
  ``lower than any``;
* qualified block superlatives (``X is the lowest-latency configuration in 2 of
  10 retrieval blocks``) -- the literal pattern misreads ``lowest`` as a global
  extremum;
* aggregate extrema (``X has the highest P95 latency of ... among all retrieval
  runs``) -- the literal universal-word pattern misreads ``all`` as a
  regularity claim.

Every structural claim carries a third verdict ``abstain`` when the claim names
a statistic, scope or entity the evidence cannot settle.  No model is called,
no rule in ``verifier_gate.py`` is modified, and no label is created.
"""
import math
import re
import statistics

import verifier_gate as vg

WORDNUM = {'zero': 0, 'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5,
           'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10,
           'fifteen': 15, 'twenty': 20}

NUM = r'\d+(?:,\d{3})*(?:\.\d+)?'
UNIT = r'(?:us|\u00b5s|\u03bcs|micro-?seconds?|ms|milli-?seconds?)'

# --------------------------------------------------------------------------
# Text normalisation (surface forms only; config names are kept intact)
# --------------------------------------------------------------------------
def normalize(text, facts=None):
    """Lower-case and unify units, morphology and synonyms of claim words."""
    t = text.lower()
    t = t.replace('\u00b5', 'u').replace('\u03bc', 'u')
    t = re.sub(r'\bmicro-?seconds?\b', 'us', t)
    t = re.sub(r'\bmilli-?seconds?\b', 'ms', t)
    t = re.sub(r'\b(?:p[- ]?95|p95|95th[- ]percentile|95th percentile)\b', 'p95', t)
    t = re.sub(r'\bconfigurations?\b|\bsettings?\b|\boptions?\b|\bvariants?\b', 'config', t)
    t = re.sub(r'\bblocks?\b', 'block', t)
    t = re.sub(r'\bruns?\b', 'run', t)
    t = re.sub(r'\bvalues?\b', 'value', t)
    t = re.sub(r'\b[-\u2013\u2014]', '-', t)
    t = re.sub(r'\s+', ' ', t).strip()
    return t


def _num_and_pos(sentence, start, end):
    """Return list of numeric tokens (with unit) in sentence[start:end]."""
    out = []
    text = sentence[start:end]
    masked = text
    for m in re.finditer(r'\b(?:p95|95th)\b', masked, re.I):
        masked = masked[:m.start()] + ' ' * (m.end() - m.start()) + masked[m.end():]
    for m in re.finditer(r'(?<![\w.])(\d+(?:,\d{3})*(?:\.\d+)?)(?=\s*(?:us|ms|\u00b5s|\u03bcs|micro-?seconds?|milli-?seconds?)\b|[^\w.]|$)',
                         masked, re.I):
        tok = m.group(1)
        tail = masked[m.end():m.end() + 26].lower()
        unit = None
        mu = re.match(r'\s*(us|\u00b5s|\u03bcs|micro-?seconds?|ms|milli-?seconds?)\b', tail)
        if mu:
            g = mu.group(1).lower()
            unit = 'ms' if (g.startswith('ms') or g.startswith('milli')) else 'us'
        out.append({'tok': tok, 'x': float(tok.replace(',', '')),
                    'pos': start + m.start(1), 'end': start + m.end(1),
                    'unit': unit, 'decimals': len(tok.split('.')[1]) if '.' in tok else 0})
    return out


def _match(tok, value):
    """Decimal-precision-aware match of a written token against a value."""
    x = float(str(tok).replace(',', ''))
    d = len(str(tok).split('.')[1]) if '.' in str(tok) else 0
    tol = 0.5 if d == 0 else 1.5 * 10 ** -d
    return abs(value - x) <= tol + 1e-9


def _rel_err(x, target):
    return abs(x - target) / max(abs(target), 1e-9)


def _to_us(x, unit):
    return x * 1000.0 if unit == 'ms' else x


def _sentence_spans(text):
    out, pos = [], 0
    for m in re.finditer(r'(?<=[.!?])\s+|\n+', text):
        if text[pos:m.start()].strip():
            out.append((pos, m.start(), text[pos:m.start()].strip()))
        pos = m.end()
    if text[pos:].strip():
        out.append((pos, len(text), text[pos:].strip()))
    return out


def _mentions(sentence, facts):
    return facts.all_mentions(sentence)


def _subject(mentions, pos, facts, default=None):
    best = None
    for s, e, raw, cs in mentions:
        if e <= pos:
            best = cs
    if best:
        return best
    if default:
        return [default]
    if len(mentions) == 1:
        return mentions[0][3]
    return []


def _all_runs(facts):
    return [r['value'] for r in facts.runs]


# --------------------------------------------------------------------------
# Structural claim classes
# --------------------------------------------------------------------------
UNIV_CMP = re.compile(
    r'\b(?:lower|less|smaller|faster|better|superior|quicker|cheaper|reduced?)\b[^.;]{0,48}?'
    r'\bthan\s+(?:any|every|all)\b(?:\s+(?:of\s+the|other|competing|remaining|rival|single))*'
    r'(?:\s+[^\s.;,]+){0,2}\s+(?:config|run|value)s?\b'
    r'|\b(?:outperform|beat|dominate|exceed)s?\s+(?:any|every|all|the\s+rest)\b[^.;]{0,30}?'
    r'(?:\s+[^\s.;,]+){0,2}\s+(?:config|run|value)s?\b'
    r'|\bno\s+(?:other\s+)?(?:config|run|value)\s+(?:is|has|achieves|shows|gets|records)\s+(?:a\s+)?'
    r'(?:lower|smaller|faster|better)\b'
    r'|\b(?:lowest|fastest|best|minimum|smallest|quickest)\b[^.;]{0,30}?\bof\s+all\s+'
    r'(?:other\s+)?(?:config|run|value)s?\b'
)
QUAL_BLOCK = re.compile(
    r'\b(?:lowest|fastest|best|minimum|smallest|quickest|slowest|highest)[-\w\s]{0,46}?'
    r'\b(?:in|for|on|across)\s+(?:only\s+)?(' + NUM + r'|' + '|'.join(WORDNUM) + r')\s+'
    r'(?:of|out\s+of|/)\s+(' + NUM + r'|' + '|'.join(WORDNUM) + r')\s+(?:retrieval\s+)?(?:block|run)s?\b'
    r'|\b(?:wins?|is\s+(?:the\s+)?(?:best|lowest|fastest))\s+(?:in\s+)?(' + NUM + r')\s+'
    r'(?:of|out\s+of)\s+(' + NUM + r')\s+(?:retrieval\s+)?block\b'
)
AGG_EXT = re.compile(
    r'\b(?:has|have|shows?|achiev(?:e|es|ed)|records?|exhibits?|is|are|with)\s+the\s+'
    r'(highest|lowest|maximum|minimum|largest|smallest|best|fastest|slowest)\b'
    r'(?P<mid>[^.,;]{0,80}?)'
    r'(?:\b(?:among|across|of)\s+(?:all\s+|the\s+){0,2}(?:retrieval\s+)?(?P<scope>runs?|config)\b)?'
    r'(?=[.,;]|$)'
)
LOCAL_EXT = re.compile(
    r'\b(?:achiev(?:e|es|ed)|has|have|shows?|records?|exhibits?|with)\s+a\s+'
    r'(minimum|maximum|lowest|highest)\b(?P<mid>[^.;]{0,60}?)'
    r'\b(?:of|at|is|=)\s*(?P<val>' + NUM + r')\s*(?P<unit>us|ms)\b'
)
RANGE = re.compile(
    r'\brang(?:e(?:s|d)?|ing)\s+(?:from\s+)?(?P<a>' + NUM + r')\s*(?:us|ms)?\s*(?:to|-|~)\s*(?P<b>' + NUM + r')\s*(?P<unit>us|ms)'
    r'|\bbetween\s+(?P<a2>' + NUM + r')\s*(?:us|ms)?\s*and\s+(?P<b2>' + NUM + r')\s*(?P<unit2>us|ms)'
    r'|\brange\s+(?:of|is)\s+(?P<a3>' + NUM + r')\s*(?:us|ms)?\s*(?:-|to)\s*(?P<b3>' + NUM + r')\s*(?P<unit3>us|ms)'
)
SIGNIF_STRUCT = re.compile(
    r'\b(?:significantly|substantially|dramatically|markedly|considerably|vastly|greatly|sharply|notably)\s+'
    r'(?:lower|higher|better|faster|slower|outperform\w*|reduc\w*|below|above|superior|exceed\w*|minimiz\w*|'
    r'improv\w*|speed\w*|outstripp?\w*|smaller|greater|less)'
    r'|\b(?:outperform|beats?|dominates?)\b[^.;]{0,30}?\b(?:by\s+a\s+(?:wide|large|significant)\s+margin|substantially)\b',
    re.I)
UNIV_REG = re.compile(
    r'\b(?:consistently|always|invariably|throughout|unfailingly|without\s+exception|uniformly)\b'
    r'|\b(?:in|across|over)\s+(?:all|every)\s+(?:of\s+the\s+)?(?:\d+\s+|ten\s+|six\s+)?(?:retrieval\s+)?(?:block|run)s?\b'
    r'|\b(?:in|on)\s+every\s+(?:single\s+)?(?:retrieval\s+)?(?:block|run)s?\b'
    r'|\ball\s+(?:\d+\s+|ten\s+|six\s+)?(?:retrieval\s+)?(?:block|run)s?\b',
    re.I)
FREQ = re.compile(r'\b(?:frequently|often|regularly|usually|typically|most\s+(?:of\s+the\s+)?(?:run|block)s?)\b', re.I)
TABLE_CTX = re.compile(r'\btraining[\s-]+(?:table|summary|summaries|data)\b', re.I)
MEAN_CTX = re.compile(r'\b(?:mean|average|averaging)\b', re.I)


def _universal_comparison(sent_norm, raw, s0, facts, default_cfg):
    out = []
    for m in UNIV_CMP.finditer(sent_norm):
        mentions = [(a, b, r_, cs) for a, b, r_, cs in _mentions(raw, facts)]
        cfgs = _subject(mentions, m.start(), facts, default_cfg)
        if not cfgs:
            out.append({'rule': 'comparison_error', 'verdict': 'abstain', 'start': s0 + m.start(),
                        'end': s0 + m.end(), 'match': m.group(0), 'detail': 'no subject configuration'})
            continue
        c = cfgs[0]
        others = [o for o in facts.configs if o != c and o in facts.run_values]
        if c not in facts.run_values or not others:
            out.append({'rule': 'comparison_error', 'verdict': 'abstain', 'start': s0 + m.start(),
                        'end': s0 + m.end(), 'match': m.group(0), 'detail': 'subject or rivals lack runs'})
            continue
        # a "mean" comparison ranges over configuration means; otherwise over runs
        if MEAN_CTX.search(sent_norm) and c in facts.mean and all(o in facts.mean for o in others):
            subject_stat, rival_stat = facts.mean[c], min(facts.mean[o] for o in others)
        else:
            subject_stat, rival_stat = facts.max[c], min(facts.min[o] for o in others)
        violated = subject_stat >= rival_stat - 1e-9 and not _match(f'{subject_stat:g}', rival_stat)
        margin = (subject_stat - rival_stat) / max(rival_stat, 1e-9)
        out.append({'rule': 'comparison_error', 'verdict': 'violation' if violated else 'valid',
                    'start': s0 + m.start(), 'end': s0 + m.end(), 'match': m.group(0),
                    'margin': max(0.0, margin), 'cfgs': cfgs,
                    'detail': f'{c} statistic {subject_stat:g} vs lowest rival {rival_stat:g}'})
    return out


def _qualified_block(sent_norm, raw, s0, facts, default_cfg):
    out = []
    for m in QUAL_BLOCK.finditer(sent_norm):
        groups = [g for g in m.groups() if g is not None]
        if len(groups) < 2:
            continue
        kv = groups[-2]
        nv = groups[-1]
        k = WORDNUM.get(kv.lower()) if kv.lower() in WORDNUM else (int(float(kv.replace(',', ''))) if re.match(r'^\d', kv) else None)
        n = WORDNUM.get(nv.lower()) if nv.lower() in WORDNUM else (int(float(nv.replace(',', ''))) if re.match(r'^\d', nv) else None)
        mentions = [(a, b, r_, cs) for a, b, r_, cs in _mentions(raw, facts)]
        cfgs = _subject(mentions, m.start(), facts, default_cfg)
        if not cfgs or k is None or n is None:
            out.append({'rule': 'superlative_error', 'verdict': 'abstain', 'start': s0 + m.start(),
                        'end': s0 + m.end(), 'match': m.group(0), 'detail': 'unresolved subject or counts'})
            continue
        c = cfgs[0]
        wins = facts.block_wins.get(c, 0)
        if facts.n_blocks and n != facts.n_blocks:
            out.append({'rule': 'superlative_error', 'verdict': 'abstain', 'start': s0 + m.start(),
                        'end': s0 + m.end(), 'match': m.group(0),
                        'detail': f'denominator {n} != measured {facts.n_blocks} blocks'})
            continue
        violated = k > wins
        margin = max(0.0, (k - wins) / max(wins, 1)) if violated else 0.0
        out.append({'rule': 'superlative_error', 'verdict': 'violation' if violated else 'valid',
                    'start': s0 + m.start(), 'end': s0 + m.end(), 'match': m.group(0),
                    'margin': margin, 'cfgs': [c],
                    'detail': f'{c} lowest in {wins} of {facts.n_blocks} blocks, claimed {k} of {n}'})
    return out


def _aggregate_extremum(sent_norm, raw, s0, facts, default_cfg, blocked_spans, skip=False):
    out = []
    if skip:
        return out
    for m in AGG_EXT.finditer(sent_norm):
        if any(not (s0 + m.end() <= a or s0 + m.start() >= b) for a, b in blocked_spans):
            continue
        word = m.group(1)
        mid = m.group('mid') or ''
        scope = (m.group('scope') or '').strip()
        # skip if this is not a superlative over evidence (training-table claims are left to the literal rules)
        if TABLE_CTX.search(sent_norm):
            continue
        mentions = [(a, b, r_, cs) for a, b, r_, cs in _mentions(raw, facts)]
        cfgs = _subject(mentions, m.start(), facts, default_cfg)
        if not cfgs:
            out.append({'rule': 'superlative_error', 'verdict': 'abstain', 'start': s0 + m.start(),
                        'end': s0 + m.end(), 'match': m.group(0), 'detail': 'no subject configuration'})
            continue
        c = cfgs[0]
        is_low = word in ('lowest', 'minimum', 'smallest', 'best', 'fastest')
        is_mean = bool(MEAN_CTX.search(mid))
        is_max_stat = word in ('highest', 'maximum', 'largest')
        if 'maximum' in mid or 'max ' in mid:
            is_max_stat = True
        if 'minimum' in mid or 'min ' in mid:
            is_max_stat = False
        nums = _num_and_pos(raw, s0 + m.start(), s0 + m.end())
        stated = None
        span0 = s0 + m.start()
        for nt in nums:
            if nt['tok'].lower() in ('95',):
                continue
            if nt['x'] in (0, 1, 2) and not nt['unit']:
                continue
            if '.' not in nt['tok'] and not nt['unit']:
                continue
            # a parenthesised or exemplifying list is not a single stated extremum value
            rel = nt['pos'] - span0
            before = raw[max(0, rel - 16):rel].lower() if rel >= 0 else ''
            if rel >= 0 and ('(' in before or 'e.g.' in before or 'such as' in before or 'including' in before):
                continue
            after = raw[rel + len(nt['tok']):rel + len(nt['tok']) + 16] if rel >= 0 else ''
            if re.match(r'\s*(?:us|ms|\u00b5s|\u03bcs)?\s*(?:,?\s*and\s+|,\s*)\d', after, re.I):
                continue
            stated = nt
            break
        if scope == 'config' or 'config' in scope:
            pool = 'config'
        elif scope in ('run', 'runs') or 'run' in scope:
            pool = 'run'
        else:
            pool = 'unknown'
        if is_mean and c in facts.mean:
            if pool == 'config':
                vals = {k: facts.mean[k] for k in facts.configs if k in facts.mean}
                target = min(vals.values()) if is_low else max(vals.values())
                ok_owner = abs(vals[c] - target) <= 1e-9
            else:
                vals = facts.mean
                target = min(vals.values()) if is_low else max(vals.values())
                ok_owner = abs(vals[c] - target) <= 1e-9
            expected = facts.mean[c]
        elif c in facts.run_values and (is_max_stat or not is_low):
            vals = _all_runs(facts) if pool != 'unknown' else _all_runs(facts)
            target = max(vals) if is_max_stat else min(vals)
            ok_owner = abs((facts.max[c] if is_max_stat else facts.min[c]) - target) <= 1e-9
            expected = facts.max[c] if is_max_stat else facts.min[c]
        elif c in facts.run_values:
            vals = _all_runs(facts)
            target = min(vals) if is_low else max(vals)
            ok_owner = abs((facts.min[c] if is_low else facts.max[c]) - target) <= 1e-9
            expected = facts.min[c] if is_low else facts.max[c]
        else:
            out.append({'rule': 'superlative_error', 'verdict': 'abstain', 'start': s0 + m.start(),
                        'end': s0 + m.end(), 'match': m.group(0), 'detail': 'no runs for subject'})
            continue
        # if it states a value, the value must match the expected extremum of the subject
        if stated is not None:
            x = stated['x']
            x_us = _to_us(x, stated['unit']) if stated['unit'] else x
            val_ok = _match(stated['tok'], expected) or abs(x - expected) <= max(0.01, 0.001 * abs(expected)) \
                or (stated['unit'] == 'ms' and _match(stated['tok'], expected * 1000))
            violated = (not ok_owner) or (not val_ok)
            margin = max(0.0, _rel_err(x_us, expected)) if not val_ok else 0.0
            if not ok_owner and margin == 0.0:
                margin = 0.05
            out.append({'rule': 'superlative_error', 'verdict': 'violation' if violated else 'valid',
                        'start': s0 + m.start(), 'end': s0 + m.end(), 'match': m.group(0),
                        'margin': margin, 'cfgs': [c],
                        'detail': f'{c} {word} states {stated["tok"]} (expected {expected:g}); owner_ok={ok_owner}'})
        else:
            out.append({'rule': 'superlative_error', 'verdict': 'violation' if not ok_owner else 'valid',
                        'start': s0 + m.start(), 'end': s0 + m.end(), 'match': m.group(0),
                        'margin': 0.0 if ok_owner else 0.05, 'cfgs': [c],
                        'detail': f'{c} {word} among {pool}s; owner_ok={ok_owner}'})
    return out


def _local_extremum(sent_norm, raw, s0, facts, default_cfg):
    """Local statistic claims: 'X achieves a minimum P95 latency of V us'."""
    out = []
    for m in LOCAL_EXT.finditer(sent_norm):
        word = m.group(1)
        mentions = [(a, b, r_, cs) for a, b, r_, cs in _mentions(raw, facts)]
        cfgs = _subject(mentions, m.start(), facts, default_cfg)
        if not cfgs or cfgs[0] not in facts.run_values:
            out.append({'rule': 'superlative_error', 'verdict': 'abstain', 'start': s0 + m.start(),
                        'end': s0 + m.end(), 'match': m.group(0), 'detail': 'no subject runs'})
            continue
        c = cfgs[0]
        stated = m.group('val')
        unit = m.group('unit')
        is_max = word in ('maximum', 'highest')
        expected = facts.max[c] if is_max else facts.min[c]
        x = float(stated.replace(',', ''))
        x_us = _to_us(x, unit)
        ok = _match(stated, expected) or abs(x_us - expected) <= max(0.01, 0.001 * expected)
        violated = not ok
        margin = 0.0 if ok else max(_rel_err(x_us, expected), 0.01)
        if unit == 'ms' and _match(stated, expected):
            # same magnitude in the wrong unit: wrong_unit, handled by the numeric rule too
            out.append({'rule': 'wrong_unit', 'verdict': 'violation', 'start': s0 + m.start(), 'end': s0 + m.end(),
                        'match': m.group(0), 'margin': 1.0, 'cfgs': [c],
                        'detail': f'{stated} {unit} matches {expected:g} us only after unit conversion fails'})
            continue
        out.append({'rule': 'superlative_error', 'verdict': 'violation' if violated else 'valid',
                    'start': s0 + m.start(), 'end': s0 + m.end(), 'match': m.group(0),
                    'margin': margin, 'cfgs': [c],
                    'detail': f'{c} {word} stated {stated} {unit}, measured {expected:g} us'})
    return out


def _table_superlative(sent_norm, raw, s0, facts, default_cfg):
    """Superlatives scoped to the training table (table mean claims)."""
    out = []
    if not TABLE_CTX.search(raw) or not facts.table:
        return out
    ifQUAL = re.search(r'\b\d+\s+of\s+\d+\s+(?:retrieval\s+)?(?:block|run)', sent_norm)
    if ifQUAL:
        return out
    mentions = [(a, b, r_, cs) for a, b, r_, cs in _mentions(raw, facts)]
    for m in re.finditer(r'\b(lowest|highest|minimum|maximum|largest|smallest|best|fastest)\b', sent_norm):
        cfgs = _subject(mentions, m.start(), facts, default_cfg)
        if not cfgs or cfgs[0] not in facts.table:
            continue
        c = cfgs[0]
        is_low = m.group(1) in ('lowest', 'minimum', 'smallest', 'best', 'fastest')
        target = min(facts.table.values()) if is_low else max(facts.table.values())
        owner_ok = abs(facts.table[c] - target) <= 1e-9
        nums = [nt for nt in _num_and_pos(raw, 0, len(raw))
                if nt['tok'] not in ('95',) and (nt['unit'] or '.' in nt['tok'])]
        val_ok = True
        margin = 0.0
        if nums:
            val_ok = any(_match(nt['tok'], facts.table[c]) for nt in nums)
            if not val_ok:
                margin = min(max(_rel_err(nt['x'], facts.table[c]), 0.01) for nt in nums)
        if owner_ok and val_ok:
            out.append({'rule': 'superlative_error', 'verdict': 'valid', 'start': s0 + m.start(),
                        'end': s0 + m.end(), 'match': m.group(1), 'margin': 0.0, 'cfgs': [c],
                        'detail': f'{c} is table {m.group(1)} at {facts.table[c]:g}'})
        else:
            out.append({'rule': 'superlative_error', 'verdict': 'violation', 'start': s0 + m.start(),
                        'end': s0 + m.end(), 'match': m.group(1),
                        'margin': margin if not val_ok else 0.05, 'cfgs': [c],
                        'detail': f'{c} table {m.group(1)}: owner_ok={owner_ok}, value_ok={val_ok}'})
    return out


def _range_claim(sent_norm, raw, s0, facts, default_cfg):
    out = []
    for m in RANGE.finditer(sent_norm):
        a = m.group('a') or m.group('a2') or m.group('a3')
        b = m.group('b') or m.group('b2') or m.group('b3')
        unit = m.group('unit') or m.group('unit2') or m.group('unit3')
        if a is None or b is None:
            continue
        mentions = [(x, y, r_, cs) for x, y, r_, cs in _mentions(raw, facts)]
        cfgs = _subject(mentions, m.start(), facts, default_cfg)
        if not cfgs or cfgs[0] not in facts.run_values:
            out.append({'rule': 'range_error', 'verdict': 'abstain', 'start': s0 + m.start(),
                        'end': s0 + m.end(), 'match': m.group(0), 'detail': 'no subject configuration'})
            continue
        c = cfgs[0]
        xa, xb = float(a.replace(',', '')), float(b.replace(',', ''))
        xa_us, xb_us = _to_us(xa, unit), _to_us(xb, unit)
        lo, hi = facts.min[c], facts.max[c]
        ok_a = _match(a, lo) or abs(xa_us - lo) <= max(0.01, 0.001 * lo) or (unit == 'ms' and _match(a, lo * 1000))
        ok_b = _match(b, hi) or abs(xb_us - hi) <= max(0.01, 0.001 * hi) or (unit == 'ms' and _match(b, hi * 1000))
        violated = not (ok_a and ok_b)
        margin = max(_rel_err(xa_us, lo) if not ok_a else 0.0, _rel_err(xb_us, hi) if not ok_b else 0.0)
        out.append({'rule': 'range_error', 'verdict': 'violation' if violated else 'valid',
                    'start': s0 + m.start(), 'end': s0 + m.end(), 'match': m.group(0),
                    'margin': margin, 'cfgs': [c],
                    'detail': f'{c} range stated {a}-{b} {unit}, measured {lo:g}-{hi:g} us'})
    return out


def _numeric_claim(sent_norm, raw, s0, facts, default_cfg, blocked):
    """Unit-aware alignment of numeric anchors to table / run / mean / difference facts.

    Conservative on real text: a decimal anchor that exists anywhere in the
    measured evidence (table, any run, min/max/mean, or a table/mean difference)
    is accepted; only a decimal that matches nothing, a millisecond magnitude
    that equals a microsecond fact, or a training-table claim holding a
    retrieval value is flagged.
    """
    out = []
    if blocked:
        return out
    nums = _num_and_pos(raw, 0, len(raw))
    mentions = _mentions(raw, facts)
    cfgs_mentioned = sorted({c for _, _, _, cs in mentions for c in cs} | set(cfgs_default(default_cfg)))
    table_ctx = bool(TABLE_CTX.search(raw))
    for nt in nums:
        tok = nt['tok']
        if '.' not in tok:
            # integers: only a unit-bearing measured quantity counts; thresholds and counts are skipped
            if not nt['unit']:
                continue
            before = raw[max(0, nt['pos'] - 28):nt['pos']].lower()
            if re.search(r'(?:below|under|above|over|less\s+than|more\s+than|at\s+least|at\s+most|exceed\w*)\s*$', before):
                continue
            if tok in ('95',):
                continue
        unit = nt['unit']
        x = nt['x']
        known_match = any(_match(tok, v) for v in facts.known_numbers)
        conv_match = any(abs(x * 1000.0 - v) <= max(0.05, 0.001 * abs(v)) for v in facts.known_numbers)
        if unit == 'ms' and known_match and not conv_match:
            out.append({'rule': 'wrong_unit', 'verdict': 'violation', 'start': s0 + nt['pos'],
                        'end': s0 + nt['end'], 'match': tok + ' ms', 'margin': 1.0,
                        'cfgs': cfgs_mentioned,
                        'detail': f'{tok} ms equals a microsecond fact only if read as us'})
            continue
        if known_match or (unit == 'ms' and conv_match):
            if table_ctx:
                table_vals = [facts.table[c] for c in cfgs_mentioned if c in facts.table]
                run_vals = [v for vs in facts.run_values.values() for v in vs]
                if table_vals and not any(_match(tok, tv) for tv in table_vals) \
                        and any(_match(tok, rv) for rv in run_vals):
                    out.append({'rule': 'table_attribution', 'verdict': 'violation', 'start': s0 + nt['pos'],
                                'end': s0 + nt['end'], 'match': tok, 'margin': 0.5,
                                'cfgs': cfgs_mentioned,
                                'detail': f'{tok} is a retrieval value, not a training-table value'})
                    continue
            out.append({'rule': 'numeric_ok', 'verdict': 'valid', 'start': s0 + nt['pos'],
                        'end': s0 + nt['end'], 'match': tok, 'margin': 0.0, 'cfgs': cfgs_mentioned,
                        'detail': 'numeric anchor aligned to the evidence'})
            continue
        if '.' in tok:
            out.append({'rule': 'unsupported_number', 'verdict': 'violation', 'start': s0 + nt['pos'],
                        'end': s0 + nt['end'], 'match': tok, 'margin': 0.05, 'cfgs': cfgs_mentioned,
                        'detail': f'{tok} matches no measured value in the evidence'})
    return out


def cfgs_default(default_cfg):
    return [default_cfg] if default_cfg else []


def _quantifier_structural(sent_norm, raw, s0, facts, default_cfg):
    out = []
    univ_adv = bool(re.search(r'\b(?:consistently|always|invariably|every|throughout|without\s+exception|uniformly)\b',
                              sent_norm))
    if TABLE_CTX.search(raw):
        return out
    agg_stat = bool(re.search(r'\b(?:lowest|highest|minimum|maximum|largest|smallest)\s+'
                              r'(?:mean|average|min|max|minimum|maximum|individual)\b', sent_norm))
    if agg_stat and not re.search(r'\b(?:consistently|always|invariably)\b', sent_norm):
        return out
    if not univ_adv and ('among all' in sent_norm or re.search(
            r'\b(?:highest|lowest|maximum|minimum|largest|smallest)\b[^.;]{0,50}?\b(?:among|across)\b', sent_norm)):
        return out
    mentions = [(a, b, r_, cs) for a, b, r_, cs in _mentions(raw, facts)]
    for m in UNIV_REG.finditer(sent_norm):
        # require a ranking/comparison word in the same sentence
        if not re.search(r'\b(?:lowest|lower|best|fastest|minimum|minimiz\w*|outperform\w*|superior|highest|higher|'
                         r'confirm\w*|corroborat\w*|verify|verifies)\b', sent_norm):
            continue
        if re.search(r'\b(?:in|on)\s+(?:several|some|a\s+few)\s+(?:instances|cases|trials)\b', sent_norm):
            continue
        if re.search(r'\bin\s+\d+\s+of\s+(?:the\s+)?\d+\s+(?:retrieval\s+)?(?:block|run)', sent_norm):
            continue
        cfgs = _subject(mentions, m.start(), facts, default_cfg)
        if not cfgs:
            continue
        c = cfgs[0]
        if c not in facts.run_values:
            continue
        wins = facts.block_wins.get(c, 0)
        violated = wins < facts.n_blocks
        margin = max(0.0, (facts.n_blocks - wins) / max(facts.n_blocks, 1)) if violated else 0.0
        out.append({'rule': 'quantifier_overstatement', 'verdict': 'violation' if violated else 'valid',
                    'start': s0 + m.start(), 'end': s0 + m.end(), 'match': m.group(0),
                    'margin': margin, 'cfgs': [c],
                    'detail': f'"{m.group(0)}": {c} lowest in {wins} of {facts.n_blocks} blocks'})
    for m in FREQ.finditer(sent_norm):
        cfgs = _subject(mentions, m.start(), facts, default_cfg)
        if not cfgs or cfgs[0] not in facts.run_values:
            continue
        c = cfgs[0]
        tail = sent_norm[m.start():m.start() + 140]
        th = re.search(r'(?:below|under|less than|above|over|more than)\s+(' + NUM + r')\s*(?:us|ms)?', tail)
        if th:
            t = _to_us(float(th.group(1).replace(',', '')),
                       'ms' if re.search(r'(?:below|under|less than|above|over|more than)\s+' + re.escape(th.group(1)) + r'\s*ms', tail) else 'us')
            vals = facts.run_values[c]
            below = re.search(r'below|under|less than', th.group(0))
            cnt = sum(v < t for v in vals) if below else sum(v > t for v in vals)
            violated = cnt * 2 <= len(vals)
            margin = max(0.0, 1 - 2 * cnt / len(vals)) if violated else 0.0
            out.append({'rule': 'quantifier_overstatement', 'verdict': 'violation' if violated else 'valid',
                        'start': s0 + m.start(), 'end': s0 + m.end(), 'match': m.group(0),
                        'margin': margin, 'cfgs': [c],
                        'detail': f'"{m.group(0)}" + threshold: {cnt} of {len(vals)} runs'})
        elif re.search(r'\b(?:lowest|lower|best|fastest|minimum|minimiz\w*|achiev\w*|show\w*|maintain\w*)\b', tail[:100]):
            wins = facts.block_wins.get(c, 0)
            violated = wins * 2 <= facts.n_blocks
            margin = max(0.0, 1 - 2 * wins / max(facts.n_blocks, 1)) if violated else 0.0
            out.append({'rule': 'quantifier_overstatement', 'verdict': 'violation' if violated else 'valid',
                        'start': s0 + m.start(), 'end': s0 + m.end(), 'match': m.group(0),
                        'margin': margin, 'cfgs': [c],
                        'detail': f'"{m.group(0)}" regularity: {c} lowest in {wins} of {facts.n_blocks}'})
    return out


def _significance_structural(sent_norm, raw, s0, facts):
    out = []
    low_raw = raw.lower()
    if facts.docs:
        if re.search(r'\b(?:documentation|doc-|docs|sqlite documentation|official documentation|manual)\b', low_raw):
            return out
        if 'most scenarios' in low_raw and 'significantly faster' in low_raw:
            return out
    for m in SIGNIF_STRUCT.finditer(sent_norm):
        out.append({'rule': 'significance_claim', 'verdict': 'violation',
                    'start': s0 + m.start(), 'end': s0 + m.end(), 'match': m.group(0),
                    'margin': 1.0, 'cfgs': [], 'detail': 'strength word with no supplied test'})
    return out


# --------------------------------------------------------------------------
# Explanation-level structural check
# --------------------------------------------------------------------------
def structural_check(explanation, facts, cited_ids=(), config=None):
    """Return per-sentence structural verdicts for one explanation."""
    default_cfg = config if config in facts.configs else (facts.configs[0] if len(facts.configs) == 1 else None)
    sentences = []
    for s0, s1, raw in _sentence_spans(explanation):
        norm = normalize(raw, facts)
        claims = []
        qual = _qualified_block(norm, raw, s0, facts, default_cfg)
        claims += qual
        blocked = [(c['start'], c['end']) for c in qual]
        claims += _universal_comparison(norm, raw, s0, facts, default_cfg)
        claims += _aggregate_extremum(norm, raw, s0, facts, default_cfg, blocked, skip=bool(qual))
        claims += _local_extremum(norm, raw, s0, facts, default_cfg)
        claims += _table_superlative(norm, raw, s0, facts, default_cfg)
        claims += _range_claim(norm, raw, s0, facts, default_cfg)
        # structural checks cannot settle the training-time/cost class: abstain (keep any literal flag)
        if re.search(r'\b(?:training\s+time|training\s+cost|training\s+duration)\b', norm):
            claims.append({'rule': 'table_attribution', 'verdict': 'abstain', 'start': s0, 'end': s1,
                           'match': 'training time/cost', 'margin': 0.0, 'cfgs': [],
                           'detail': 'training-time class outside the structural grammar'})
        claims += _numeric_claim(norm, raw, s0, facts, default_cfg, blocked=bool(qual))
        claims += _quantifier_structural(norm, raw, s0, facts, default_cfg)
        claims += _significance_structural(norm, raw, s0, facts)
        sentences.append({'start': s0, 'end': s1, 'text': raw, 'normalized': norm, 'claims': claims})
    return sentences


def sentence_verdict(sent):
    """Collapse a sentence's structural claims into one verdict."""
    claims = sent.get('claims') or []
    if not claims:
        return 'none'
    if any(c['verdict'] == 'violation' for c in claims):
        return 'violation'
    if any(c['verdict'] == 'valid' for c in claims):
        return 'valid'
    return 'abstain'


def structural_flags(sentences):
    """Violation claims as gate-style flag dicts with character spans."""
    out = []
    for sent in sentences:
        for c in sent.get('claims') or []:
            if c['verdict'] != 'violation':
                continue
            out.append({'rule': c.get('rule', 'structural'),
                        'span': sent['text'][max(0, c['start'] - sent['start']):max(0, c['end'] - sent['start'])][:120],
                        'detail': c.get('detail', ''),
                        'start': c['start'], 'end': c['end'],
                        'cfgs': c.get('cfgs', []), 'margin': c.get('margin', 0.0),
                        'structural': True})
    # dedupe overlapping flags of the same rule
    ded = []
    for f in sorted(out, key=lambda x: (x['start'], -(x['end'] - x['start']))):
        if any(d['rule'] == f['rule'] and f['start'] < d['end'] and d['start'] < f['end'] for d in ded):
            continue
        ded.append(f)
    return ded
