# Semantos #410 — ACL 2027 loop iteration 2 fix pass (2027-01-01)

<!-- at-a-glance -->
> **What this page gives you:** the loop iteration 2 fix pass (2027-01-01) — the mock-review scores of `d4921dd`, the three analyses/edits that answer W1, W3 and W4, what could not be done, and the honest ceiling.

## At a glance

| Item | Value | Source (section below) |
|---|---|---|
| Mock review of `d4921dd` | Soundness 3.5 · Excitement 3.0 · Overall 3.0 (Findings) · Confidence 4 · Reproducibility 4 | Mock review |
| Desk-reject issues | ✅ none | Mock review |
| Weaknesses listed | 6 (W1–W6) | Mock review |
| Changes in this pass | 4 (W3 analysis · W1/Q3 sensitivity · W4 gate operating point · page budget) | Changes |
| PDF rebuild | ❌ not performed (Tectonic bundle HTTP 403, no TeX Live) | Not done |
| Re-review after pass | Soundness 3.5 · Excitement 3.5 · Overall **3.5 at most** | Not done / honest ceiling |

**Cited-subset class vs. misstatement** (W3, verified labels; from Changes item 1):

```mermaid
xychart-beta
    title "Misstated share by claim class (%)"
    x-axis [ "cross-configuration (28/41)", "own-value or table (4/36)" ]
    y-axis "Misstated (%)" 0 --> 100
    bar [68.3, 11.1]
```

| Labeling | Cross-configuration | Own-value / table |
|---|---:|---:|
| Verified | 28/41 (68.3%) | 4/36 (11.1%) |
| Blind majority | 23/41 | 4/36 |
| Strictest | 11/41 | 4/36 |

```mermaid
xychart-beta
    title "ARR scores: mock review (bars) vs re-review ceiling (line)"
    x-axis [ "Soundness", "Excitement", "Overall" ]
    y-axis "Score" 0 --> 5
    bar [3.5, 3.0, 3.0]
    line [3.5, 3.5, 3.5]
```

> [!WARNING]
> `paper/main.pdf` on main stays the `d4921dd` 95-page build after this pass and is stale relative to the pushed `.tex`; rebuild and check the p.8/p.9 boundary before any portal replacement.

---

**Base:** `leemgs/semantos` main `d4921dd` (95-page PDF; loop iteration 1→2
already applied: cited-subset sufficiency O.3, table numbering restored,
full-context 77-claim label-boundary table).
**Guideline:** `prompt-ACL2027-review-20261224-v2_1` (ARR 2026-10 scales).
**Ethics:** no new label, call or observation. Every new number is recomputed
from committed files by `code/evaluation/cited_subset_misstatement.py`;
negative/inconclusive results stay stated as such (strong-control +3.9%
inconclusive; reliance inconclusive; gate natural-text provisional).
Affiliation: SKKU only; the anonymous PDF carries no author/affiliation.

## Mock review of d4921dd (summary)

- Soundness 3.5, Excitement 3.0, Overall 3.0 (Findings), Confidence 4,
  Reproducibility 4. Desk-reject: none (8-page body, Limitations present
  without new results, anonymous, appendix two-column, AI use disclosed).
- Remaining weaknesses: W1 decision value trivial at rho=0 / post-hoc
  single-candidate second host; W2 thin human-validation chain for the
  gate; W3 citation-claim support measured only as cited-subset
  sufficiency, not linked to errors; W4 gate silent (not abstaining)
  outside its grammar; W5 definitional propositions; W6 density.

## Changes in this pass

1. **Cited-subset class x misstatement (W3).** New deterministic analysis
   `cited_subset_misstatement.py` +
   `results/model-audit-summary/cited-subset-misstatement.json`:
   cross-configuration claims (0/41 cited-set sufficient) misstate 28/41
   (68.3%) vs 4/36 own-value/table claims (11.1%); blind majority 23/41
   vs 4/36; strictest 11/41 vs 4/36; model-cluster bootstrap gap +57.2
   points (95% CI +27.0 to +82.9), leave-one-model-out +51.3 to +67.4.
   Stated in §5.2, Discussion and Appendix O.3 (new Table) as an
   association with the harder-claim confound explicit — not evidence
   that citing rival runs would prevent errors.
2. **Selection sensitivity for W100-j7 (W1/Q3).** §5.5 now reports an
   approximate Bonferroni widening across the 24 candidates
   (-12.5 to +20.3%, still crossing zero), labelled a sensitivity bound,
   not an exact selection-adjusted interval (candidates share blocks).
3. **Gate abstention operating point (W4).** §5.6 states the
   official-documentation probe as a router: decides 2/40, routes 38
   (19/20 false) to a human — safe, near-useless coverage outside the
   grammar.
4. **Page budget.** Body additions offset by compressing §4 claims,
   §5.3 mitigations, §5.4, §5.5 SQLite/format and Discussion (detail
   remains in the appendix); net body word count at or below base.

## Not done / honest ceiling

- W1/W2 cannot be closed without new data: an independent pre-registered
  confirmatory host/workload run (hosted roster included) and paid
  independent non-author labeling of unseen-38/Task B/natural text.
  No such data was fabricated.
- **PDF rebuild not performed in this environment:** tectonic bundle
  download returned HTTP 403 and no TeX Live is installed, so
  `paper/main.pdf` on main remains the d4921dd 95-page build and is stale
  relative to the pushed .tex. Rebuild with Tectonic and verify
  Conclusion ends p.8 / Limitations starts p.9 before OpenReview
  replacement (not done here, per instructions).
- Re-review after this pass: Soundness 3.5, Excitement 3.5 (the
  cited-subset/error link is a sharper, triage-usable finding),
  Overall 3.5 at most (borderline conference) — **4.0 is not honestly
  reachable** without the confirmatory decision-value result and
  independent human gate validation above. The ceiling is evidence,
  not presentation.
