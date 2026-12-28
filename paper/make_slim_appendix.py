#!/usr/bin/env python3
"""Generate the R19 slim appendix (110-appendix-slim.tex) from the canonical
110-appendix.tex.

The full-length appendix stays in 110-appendix.tex and is the single source of
truth. The ACL build inputs 110-appendix-slim.tex, which keeps in the PDF only
the appendices NOT listed in appendix_moved/manifest.json; the moved appendices
are stored verbatim in appendix_moved/S*.tex and build the supplementary
appendix (appendix_moved/appendix_moved.pdf) with the same appendix letters and
table numbers. appendix_moved/guide.tex is the Appendix Guide inserted after
\\appendix: kept/moved map plus a label bridge that re-declares the moved labels
with their full-length values. Before each kept section the LaTeX counters are
restored to their full-length values, so every number printed or referenced in
the paper is unchanged.

Usage:  python3 make_slim_appendix.py [--check]
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "110-appendix.tex"
OUT = ROOT / "110-appendix-slim.tex"
MANIFEST = ROOT / "appendix_moved" / "manifest.json"
GUIDE = ROOT / "appendix_moved" / "guide.tex"


def _section_title(line: str) -> str:
    """Brace-balanced argument of a top-level \\section{...} line."""
    i = line.index("{") + 1
    depth, j = 1, i
    while j < len(line):
        if line[j] == "\\":
            j += 2
            continue
        if line[j] == "{":
            depth += 1
        elif line[j] == "}":
            depth -= 1
            if depth == 0:
                return line[i:j]
        j += 1
    raise ValueError("unbalanced section title: " + line[:120])


def render() -> str:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    moved = {m["title"] for m in manifest["moved"]}
    resets = manifest.get("kept_resets", {})
    lines = SRC.read_text(encoding="utf-8").splitlines()
    app_i = next(i for i, l in enumerate(lines) if l.strip() == r"\appendix")
    n = len(lines)
    sec_idx = [i for i in range(app_i + 1, n)
               if lines[i].startswith(r"\section{") or lines[i].startswith(r"\section*{")]
    out = lines[: app_i + 1]
    out.append(GUIDE.read_text(encoding="utf-8").rstrip("\n"))
    tail = []
    for k, s in enumerate(sec_idx):
        e = sec_idx[k + 1] if k + 1 < len(sec_idx) else n
        block = lines[s:e]
        doc_end = next((j for j, l in enumerate(block) if l.strip() == r"\end{document}"), None)
        if doc_end is not None:
            tail = block[doc_end:]
            block = block[:doc_end]
        title = _section_title(block[0])
        if title in moved:
            continue
        if title in resets:
            out.append(resets[title].rstrip("\n"))
        out.extend(block)
    out.extend(tail)
    return "\n".join(out) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true",
                    help="fail if 110-appendix-slim.tex is not synchronized")
    args = ap.parse_args()
    expected = render()
    if args.check:
        if not OUT.exists() or OUT.read_text(encoding="utf-8") != expected:
            print("110-appendix-slim.tex is stale; run python3 make_slim_appendix.py")
            return 1
        return 0
    OUT.write_text(expected, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
