#!/usr/bin/env python3
"""Regenerate the SVG figures in docs/figures/ (dependency-free).

Usage:  python3 docs/figures/make_figures.py
Every value below is copied from a record in docs/ (file and section named next
to it). Nothing is measured here; derived values are marked "derived".
"""
# ---- extra chart helpers (same style/accessibility conventions as svgchart.py) ----
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import svgchart as S
from html import escape as E

OUT = os.path.dirname(os.path.abspath(__file__))


def save(name, svg):
    S.save(os.path.join(OUT, name), svg)


def _f(v, fmt=None):
    return (fmt or S._fmt)(v)


def grouped(title, groups, series, unit='', source=None, w=720, h=340, fmt=None, ymax=None):
    """Vertical grouped bars. series: dict name -> list of values (None = not reported)."""
    top, bot, left = 62, 58, 40
    ph = h - top - bot
    vals = [v for s in series.values() for v in s if v is not None]
    mx = ymax or max(vals) or 1
    n, k = len(groups), len(series)
    gw = (w - left - 16) / n
    bw = gw * 0.78 / k
    out = [f'<line class="ax" x1="{left}" y1="{top+ph}" x2="{w-10}" y2="{top+ph}"/>']
    for j, name in enumerate(series):
        c = S.PAL[j % len(S.PAL)]
        out.append(f'<rect x="{12+j*170}" y="36" width="12" height="12" rx="2" fill="{c}"/>'
                   f'<text class="s" x="{28+j*170}" y="46">{E(name)}</text>')
    for i, g in enumerate(groups):
        gx = left + i * gw + gw * 0.11
        for j, (name, s) in enumerate(series.items()):
            v = s[i]
            if v is None:
                continue
            c = S.PAL[j % len(S.PAL)]
            bh = ph * v / mx
            x = gx + j * bw
            y = top + ph - bh
            out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw*0.92:.1f}" height="{max(bh,0.8):.1f}" rx="3" fill="{c}">'
                       f'<title>{E(str(g))} / {E(name)}: {_f(v, fmt)}{E(unit)}</title></rect>')
            out.append(f'<text class="s" x="{x+bw*0.46:.1f}" y="{y-4:.1f}" text-anchor="middle">{_f(v, fmt)}</text>')
        out.append(f'<text class="l" x="{left+i*gw+gw/2:.1f}" y="{top+ph+18}" text-anchor="middle">{E(str(g))}</text>')
    desc = '; '.join(f'{g}: ' + ', '.join(f'{nm} {_f(s[i], fmt) if s[i] is not None else "n/a"}{unit}'
                                          for nm, s in series.items()) for i, g in enumerate(groups))
    return S._wrap(w, h, title, ''.join(out), source, f'{title}. {desc}')


def heat(title, rows, cols, cells, source=None, w=720, labw=230, legend=None):
    """Grid of labelled tiles. cells[r][c] = (text, level) with level 0..3 (0 = robust/green ... 3 = breaks early/red)."""
    shade = ['#16a34a', '#84cc16', '#f59e0b', '#dc2626']
    rh, top = 30, 58
    cw = (w - labw - 16) / len(cols)
    h = top + rh * len(rows) + (54 if legend else 30)
    out = []
    for j, c in enumerate(cols):
        out.append(f'<text class="v" x="{labw+j*cw+cw/2:.1f}" y="{top-8}" text-anchor="middle">{E(c)}</text>')
    for i, r in enumerate(rows):
        y = top + i * rh
        out.append(f'<text class="l" x="{labw-8}" y="{y+19}" text-anchor="end">{E(r)}</text>')
        for j, c in enumerate(cols):
            t, lv = cells[i][j]
            x = labw + j * cw
            out.append(f'<rect x="{x+2:.1f}" y="{y+2}" width="{cw-4:.1f}" height="{rh-4}" rx="4" fill="{shade[lv]}">'
                       f'<title>{E(r)} / {E(c)}: {E(t)}</title></rect>'
                       f'<text class="v" x="{x+cw/2:.1f}" y="{y+19}" text-anchor="middle" style="fill:#fff">{E(t)}</text>')
    if legend:
        ly = top + rh * len(rows) + 14
        for k, lab in enumerate(legend):
            if not lab:
                continue
            out.append(f'<rect x="{12+k*175}" y="{ly}" width="12" height="12" rx="2" fill="{shade[k]}"/>'
                       f'<text class="s" x="{28+k*175}" y="{ly+10}">{E(lab)}</text>')
    desc = '; '.join(f'{r}: ' + ', '.join(f'{c} {cells[i][j][0]}' for j, c in enumerate(cols)) for i, r in enumerate(rows))
    return S._wrap(w, h, title, ''.join(out), source, f'{title}. {desc}')


def ranged(title, xlabels, series, ymin, ymax, source=None, w=720, h=330, step=0.5):
    """Line chart whose points may be ranges. series: name -> list of value | (lo, hi) | None."""
    top, bot, left = 62, 58, 44
    ph, pw = h - top - bot, w - left - 30
    n = len(xlabels)
    X = lambda i: left + pw * i / max(1, n - 1)
    Y = lambda v: top + ph - ph * (v - ymin) / (ymax - ymin)
    out = []
    v = ymin
    while v <= ymax + 1e-9:
        out.append(f'<line class="ax" x1="{left}" y1="{Y(v):.1f}" x2="{left+pw}" y2="{Y(v):.1f}" stroke-dasharray="2 3"/>'
                   f'<text class="s" x="{left-6}" y="{Y(v)+4:.1f}" text-anchor="end">{S._fmt(v)}</text>')
        v += step
    for i, lab in enumerate(xlabels):
        out.append(f'<text class="l" x="{X(i):.1f}" y="{top+ph+18}" text-anchor="middle">{E(str(lab))}</text>')
    descs = []
    for k, (name, s) in enumerate(series.items()):
        c = S.PAL[k % len(S.PAL)]
        off = (k - (len(series) - 1) / 2) * 5
        pts = []
        for i, val in enumerate(s):
            if val is None:
                continue
            lo, hi = (val, val) if not isinstance(val, tuple) else val
            pts.append((X(i) + off, Y((lo + hi) / 2), lo, hi))
        out.append(f'<polyline fill="none" stroke="{c}" stroke-width="2.2" points="{" ".join(f"{x:.1f},{y:.1f}" for x, y, _, _ in pts)}"/>')
        for x, y, lo, hi in pts:
            lab = S._fmt(lo) if lo == hi else f'{S._fmt(lo)}–{S._fmt(hi)}'
            if lo != hi:
                out.append(f'<line x1="{x:.1f}" y1="{Y(lo):.1f}" x2="{x:.1f}" y2="{Y(hi):.1f}" stroke="{c}" stroke-width="5" stroke-linecap="round" opacity="0.55"/>')
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{c}"><title>{E(name)}: {lab}</title></circle>')
        out.append(f'<rect x="{12+k*150}" y="40" width="12" height="4" fill="{c}"/><text class="s" x="{28+k*150}" y="46">{E(name)}</text>')
        descs.append(f'{name}: ' + ', '.join(f'{xlabels[i]} ' + ('n/a' if v is None else (S._fmt(v) if not isinstance(v, tuple) else f'{S._fmt(v[0])}-{S._fmt(v[1])}')) for i, v in enumerate(s)))
    return S._wrap(w, h, title, ''.join(out), source, f'{title}. ' + '; '.join(descs))


def tiles(title, items, source=None, w=720, per=3):
    """Status grid. items: (label, status, detail) with status in ok / warn / open / info."""
    col = {'ok': '#16a34a', 'warn': '#f59e0b', 'open': '#dc2626', 'info': '#2563eb'}
    mark = {'ok': '✓', 'warn': '!', 'open': '…', 'info': 'i'}
    cw = (w - 24 - (per - 1) * 10) / per
    rows = (len(items) + per - 1) // per
    h = 46 + rows * 70 + 26
    out = []
    for i, (lab, st, det) in enumerate(items):
        r, c = divmod(i, per)
        x, y = 12 + c * (cw + 10), 42 + r * 70
        out.append(f'<rect class="card" x="{x:.1f}" y="{y}" width="{cw:.1f}" height="60" rx="9"/>'
                   f'<rect x="{x:.1f}" y="{y}" width="6" height="60" rx="3" fill="{col[st]}"/>'
                   f'<circle cx="{x+24:.1f}" cy="{y+22}" r="10" fill="{col[st]}"/>'
                   f'<text class="v" x="{x+24:.1f}" y="{y+26}" text-anchor="middle" style="fill:#fff">{mark[st]}</text>'
                   f'<text class="v" x="{x+42:.1f}" y="{y+26}">{E(lab)}</text>'
                   f'<text class="s" x="{x+14:.1f}" y="{y+48}">{E(det)}</text>')
    desc = '; '.join(f'{l}: {st} ({d})' for l, st, d in items)
    return S._wrap(w, h, title, ''.join(out), source, f'{title}. {desc}')


def rangebars(title, labels, ranges, ref=None, ref_label='', xmin=0.0, xmax=1.0, source=None, w=720, labw=230, fmt=None):
    """Horizontal range bars. ranges: list of (lo, hi); ref: optional vertical reference value."""
    row, top = 32, 52
    h = top + row * len(labels) + 40
    pw = w - labw - 40
    X = lambda v: labw + pw * (v - xmin) / (xmax - xmin)
    f = fmt or S._fmt
    out = [f'<line class="ax" x1="{labw}" y1="{top+row*len(labels)}" x2="{labw+pw}" y2="{top+row*len(labels)}"/>']
    for t in (xmin, (xmin + xmax) / 2, xmax):
        out.append(f'<text class="s" x="{X(t):.1f}" y="{top+row*len(labels)+14}" text-anchor="middle">{f(t)}</text>')
    if ref is not None:
        out.append(f'<line x1="{X(ref):.1f}" y1="{top-6}" x2="{X(ref):.1f}" y2="{top+row*len(labels)}" stroke="#dc2626" stroke-width="1.5" stroke-dasharray="4 3"/>'
                   f'<text class="s" x="{X(ref)+4:.1f}" y="{top-8}">{E(ref_label)}</text>')
    for i, (lab, (lo, hi)) in enumerate(zip(labels, ranges)):
        y = top + i * row
        c = S.PAL[i % len(S.PAL)]
        out.append(f'<text class="l" x="{labw-8}" y="{y+19}" text-anchor="end">{E(lab)}</text>'
                   f'<rect x="{X(lo):.1f}" y="{y+7}" width="{max(X(hi)-X(lo),4):.1f}" height="16" rx="8" fill="{c}"><title>{E(lab)}: {f(lo)}–{f(hi)}</title></rect>'
                   f'<text class="s" x="{X(hi)+8:.1f}" y="{y+19}">{f(lo)}–{f(hi)}</text>')
    desc = ', '.join(f'{l} {f(a)}-{f(b)}' for l, (a, b) in zip(labels, ranges))
    return S._wrap(w, h, title, ''.join(out), source, f'{title}: {desc}' + (f'; reference {ref_label} {f(ref)}' if ref is not None else ''))


def segments(title, rows, xmax, source=None, w=720, labw=200, ticks=None, names=None):
    """Policy-region strips. rows: list of (label, [(start, end, name, color_index_or_None)]); end None = open to xmax."""
    row, top = 40, 56
    h = top + row * len(rows) + 64
    pw = w - labw - 24
    X = lambda v: labw + pw * min(v, xmax) / xmax
    out = []
    for v, lab in (ticks or []):
        out.append(f'<line class="ax" x1="{X(v):.1f}" y1="{top-4}" x2="{X(v):.1f}" y2="{top+row*len(rows)}" stroke-dasharray="2 3"/>'
                   f'<text class="s" x="{X(v):.1f}" y="{top+row*len(rows)+14}" text-anchor="middle">{E(str(lab))}</text>')
    legend = {}
    for i, (lab, segs) in enumerate(rows):
        y = top + i * row
        out.append(f'<text class="l" x="{labw-8}" y="{y+22}" text-anchor="end">{E(lab)}</text>')
        for a, b, name, ci in segs:
            b = xmax if b is None else b
            c = '#9ca3af' if ci is None else S.PAL[ci]
            legend[name] = c
            out.append(f'<rect x="{X(a):.1f}" y="{y+8}" width="{X(b)-X(a):.1f}" height="22" fill="{c}"><title>{E(lab)}: {E(name)} for r from {S._fmt(a)} to {S._fmt(b) if b < xmax else "∞"}</title></rect>')
            if X(b) - X(a) > 6.4 * len(name) + 8:
                out.append(f'<text class="s" x="{(X(a)+X(b))/2:.1f}" y="{y+23}" text-anchor="middle" style="fill:#fff">{E(name)}</text>')
    ly = top + row * len(rows) + 30
    for k, (name, c) in enumerate(legend.items()):
        out.append(f'<rect x="{12+k*140}" y="{ly}" width="12" height="12" rx="2" fill="{c}"/><text class="s" x="{28+k*140}" y="{ly+10}">{E(name)}</text>')
    desc = '; '.join(f'{lab}: ' + ', '.join(f'{n} {S._fmt(a)}-{"inf" if b is None else S._fmt(b)}' for a, b, n, _ in segs) for lab, segs in rows)
    return S._wrap(w, h, title, ''.join(out), source, f'{title}. {desc}')
# ---- end helpers ----

# ============================ dashboard (docs/README.md) ============================
save('dashboard_kpis.svg', S.kpis('semantos review loop — latest state (R7, 2027-01-02)', [
    ('103', 'pages · paper/main.pdf'),      # review_fix_2027-01-02_r7.md, Resulting artifact
    ('344', 'pytest passed'),               # r7 Verification log
    ('332/332', 'reproduce_paper checks'),  # r7 Verification log
    ('108/108', 'references cited'),        # r7 Verification log (Bibliography)
    ('286', 'manifest files'),              # r7 Verification log
    ('1–108', 'numbered tables'),           # r7 Verification log (Table numbering)
    ('3.5', 'Overall (latest)'),     # review_fix_2027-01-01_r3.md §4
    ('14', 'md records (derived)'),         # count of docs/*.md except README
], source='docs/review_fix_2027-01-02_r7.md (Verification log); review_fix_2027-01-01_r3.md'))

save('dashboard_status.svg', tiles('Submission gates and open items after R7', [
    ('Body ≤ 8 pages', 'ok', 'Conclusion p.8 · Limitations p.9'),   # r7 Page boundary
    ('Abstract', 'ok', '200 words (unchanged)'),                      # r7 Abstract
    ('LaTeX log', 'ok', 'Overfull 0 · undefined 0 · ?? 0'),           # r7 main.log
    ('Anonymity', 'ok', 'text, metadata, links clean'),               # r7 Anonymity
    ('Bibliography', 'ok', '108 entries · 108/108 cited'),            # r7 Bibliography
    ('Reproduction', 'ok', '332/332 · JSON regenerates'),             # r7 reproduce + cited_subset_r7.py
    ('Data manifest', 'ok', '286 files · hygiene clean'),             # r7 audit_semantos_data
    ('Rebuild', 'ok', 'two clean builds byte-identical'),             # r7 Tectonic build
    ('Review score', 'info', 'S 3.5 · E 3.5 · Overall 3.5'),          # r3 §4
    ('ρ>0 confirmation', 'open', 'pre-registered, hosted roster'),    # r7 Honest limits (blockers)
    ('Independent labels', 'open', 'paid non-author blind labels'),   # r7 Honest limits
    ('Reliance design', 'open', 'powered study still needed'),        # r7 Honest limits
], source='docs/review_fix_2027-01-02_r7.md (Verification log, Honest limits); review_fix_2027-01-01_r3.md'))

# ============================ round trends ============================
# main.pdf pages per rebuilt round: README "PDF, tests and bibliography per round" table (each row cites its record)
pr = ['ref 12-31', 'R3→R4', 'fix 12-31', 'loop 1', 'novelty', 'R31', 'R3', 'R4', 'ref 01-02', 'R5', 'R6', 'R7']
save('trend_pages.svg', S.line('paper/main.pdf pages per rebuilt round', pr,
     {'pages': [102, 103, 95, 95, 97, 97, 97, 98, 98, 100, 101, 103]},
     source='per-round table in docs/README.md (values from each record)'))
tr = ['R3→R4', 'fix 12-31', 'loop 1', 'novelty', 'R31', 'R3', 'R4', 'ref 01-02', 'R5', 'R6', 'R7']
save('trend_tests.svg', S.bars('pytest passed per round', tr,
     [295, 301, 301, 301, 312, 312, 322, 322, 331, 338, 344],
     source='per-round table in docs/README.md (values from each record)'))
# reproduce_paper.py: fix 12-31 and loop 1 "289 of 306 (17 pre-existing fails)"; novelty 306/306; final 311/311;
# r3 311/311; r4 315/315; reference_audit_2027-01-02 315/315; r5 320; r6 326; r7 332
rr = ['fix 12-31', 'loop 1', 'novelty', 'R31', 'R3', 'R4', 'ref 01-02', 'R5', 'R6', 'R7']
save('trend_reproduce.svg', grouped('reproduce_paper.py checks per round', rr,
     {'passed': [289, 289, 306, 311, 311, 315, 315, 320, 326, 332],
      'failing (pre-existing stale strings)': [17, 17, 0, 0, 0, 0, 0, 0, 0, 0]},
     source='Verification sections of each review_fix_*.md, novelty pass and reference_audit_2027-01-02.md'))
# bibliography entries: reference_audit_2026-12-31 (89, addendum 92), novelty pass (108), audits 01-01 / 01-02 (108)
save('trend_bibliography.svg', S.bars('Bibliography entries per audit', ['audit 12-31', 'addendum 12-31', 'novelty 01-01', 'audit 01-01', 'audit 01-02', 'R5 (all cited)'],
     [89, 92, 108, 108, 108, 108],
     source='reference audits 12-31, 01-01, 01-02; novelty pass; r5 item 4'))
# mock-review / strict-audit scores: loop2 (mock of d4921dd; re-review ceiling), final (strict audit of acca54f), r3 §4
save('trend_review_scores.svg', ranged('Review scores across the 2027-01-01 passes',
     ['mock d4921dd', 'after loop 2', 'R31 audit', 'R3'],
     {'Soundness': [3.5, 3.5, 3.5, 3.5], 'Excitement': [3.0, 3.5, 3.5, 3.5], 'Overall': [3.0, 3.5, 3.5, 3.5]},
     ymin=2.5, ymax=4.0,
     source='review_fix_2027-01-01_loop2.md ("3.5 at most"), _final.md, _r3.md'))

# ============================ R5 ============================
save('r5_min_sufficient_set.svg', S.donut('R5: smallest sufficient citation set for the 41 cross claims',
     ['2 IDs', '3 IDs', '4 IDs'], [11, 5, 25], center='41/41',
     source='review_fix_2027-01-02_r5.md item 1 (all within the six-ID cap)'))
orders = ['tier ordering', 'qualifier only', 'cross class', 'predicate only', 'claim words', 'characters',
          'random order', 'configuration mentions', 'numeric tokens']
save('r5_ordering_area.svg', S.hbars('R5: catch–workload area by triage ordering (77 claims)', orders,
     [0.7332, 0.6918, 0.6778, 0.6126, 0.6015, 0.5830, 0.5065, 0.5034, 0.3563], labw=200,
     source='review_fix_2027-01-02_r5.md item 2'))
save('r5_caught_at21.svg', S.hbars('R5: misstatements caught at 21 flags (of 32; expected values)', orders,
     [21, 20.05, 14.34, 12.38, 9.33, 9.00, 8.73, 9.16, 3.86], labw=200,
     source='review_fix_2027-01-02_r5.md item 2'))
save('r5_sqlite_confusion.svg', heat('R5: frozen tier-1 rule on 27 SQLite explanations',
     ['misstated readings (13)', 'clean readings (14)'], ['flagged', 'passed'],
     [[('12 caught', 0), ('1 missed', 3)], [('2 false flags', 3), ('12 passed', 0)]],
     labw=200, legend=['correct decision', '', '', 'error'],
     source='review_fix_2027-01-02_r5.md item 3 (sensitivity 92.3%, specificity 85.7%)'))

# ============================ R6 ============================
save('r6_budget_frontier.svg', S.bars('R6: claims with a sufficient list under a citation cap (of 41)',
     ['2-ID cap', '3-ID cap', '4-ID cap', '6-ID cap (actual)'], [11, 16, 41, 41],
     colors=['#f59e0b', '#f59e0b', '#16a34a', '#16a34a'],
     source='review_fix_2027-01-02_r6.md item 1; six-ID cap 41/41 from r5 item 1'))
save('r6_sufficiency_gap.svg', S.hbars('R6: sufficient claims — possible vs random vs observed (of 41)',
     ['four-ID cap, best list', 'random six-ID draw (expected)', 'observed answers'], [41, 21.58, 0],
     colors=['#16a34a', '#2563eb', '#dc2626'], labw=230,
     source='review_fix_2027-01-02_r6.md item 1 (exact inclusion–exclusion)'))
save('r6_operating_points.svg', grouped('R6: tier screen by endpoint (%)', ['sensitivity', 'specificity', 'PPV'],
     {'overstatement · tier 1': [100, 93.3, 81.0],
      'value error · tier 1': [26.7, 72.6, 19.0],
      'value error · tiers 1–2': [73.3, 51.6, 26.8]}, ymax=100, unit='%',
     source='review_fix_2027-01-02_r6.md item 4; tiers 1–2 specificity 32/62 derived from TN32/FP30'))
save('r6_flip_distance.svg', S.hbars('R6: minimum label flips before a conclusion changes', [
     'area falls below next-best ordering', 'tier-1 vs tier-2 Fisher p > 0.05', 'tier-1 and tier-2 rates equal', 'exact trend p > 0.05'],
     [3, 7, 13, 15], unit=' flips', labw=260,
     source='review_fix_2027-01-02_r6.md item 3'))

# ============================ R7 ============================
save('r7_allocation.svg', S.hbars('R7: citation slots — observed vs minimum sufficient allocation', [
     'observed cited slots', 'minimum sufficient allocation', '… of which rival IDs', 'swaps needed (minimum edits)'],
     [240, 137, 96, 94], unit=' IDs', labw=230,
     source='review_fix_2027-01-02_r7.md item 1 (greedy = lower bound = 94, gap 0 on 41/41)'))
save('r7_knapsack.svg', S.line('R7: exact knapsack frontier — sufficient claims vs total citation budget',
     ['41 IDs', '100 IDs', '137 IDs'], {'sufficient claims (of 41)': [17, 31, 41]},
     source='review_fix_2027-01-02_r7.md item 1'))
save('r7_witness_kpis.svg', S.kpis('R7: in-prompt refutation witnesses', [
     ('21/21', 'tier-1 claims refutable'), ('0/21', 'cite the witness'),
     ('0/299', 'records w/ witness ID'), ('0/4', 'rival cites refuting')],
     source='review_fix_2027-01-02_r7.md item 2'))
save('r7_cost_regions.svg', segments('R7: cost-optimal review policy by cost ratio r = c_FN / c_R', [
     ('any misstatement', [(0, 1, 'none', 9), (1, 20/7, 'tier 1', 1), (20/7, 9, 'tiers 1–2', 0), (9, None, 'all', 4)]),
     ('value error only', [(0, 41/11, 'none', 9), (41/11, 9, 'tiers 1–2', 0), (9, None, 'all', 4)]),
     ('overstatement only', [(0, 21/17, 'not stated', None), (21/17, None, 'tier 1', 1)]),
     ], xmax=12, ticks=[(1, '1'), (21/17, '21/17'), (20/7, '20/7'), (41/11, '41/11'), (9, '9')],
     source='review_fix_2027-01-02_r7.md item 3 (tier 1 never optimal for value errors)'))
save('r7_review_budget.svg', grouped('R7: reviews needed to catch a target number of misstatements',
     ['catch 21 of 32', 'catch 28 of 32'],
     {'tier order': [21, 41], 'word length': [39, 50], 'random': [51, 68]}, unit=' reviews',
     source='review_fix_2027-01-02_r7.md item 3 (Workload)'))
save('r7_area_robustness.svg', rangebars('R7: catch–workload area under cross-validation', [
     'leave-one-model-out (10)', 'leave-one-cue-family-out (3)', 'leave-one-class-out (3)'],
     [(0.7044, 0.7524), (0.7337, 0.7365), (0.6311, 0.7290)], ref=0.7332, ref_label='full data 0.7332',
     xmin=0.5, xmax=0.8, labw=230, fmt=lambda v: f'{v:.4g}',
     source='review_fix_2027-01-02_r7.md item 4; full-data area from r5 item 2'))
print('figures written to', OUT)
