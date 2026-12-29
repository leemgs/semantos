#!/usr/bin/env python3
"""Check that the submission PDF is anonymous and carries neutral metadata.

ARR desk-rejects or returns submissions whose PDF identifies the authors, and a
creation date with a non-UTC offset narrows the author's location even when no
name appears. This script reads the built PDF, not the sources, so it catches
what a reader and a metadata viewer actually see: the document text, the
document info dictionary and the links.

    python3 scripts/check_pdf_anonymity.py paper/main.pdf

Exits non-zero when anything is found. Run it after every build; `make check` in
paper/ does.
"""
import re
import sys
from pathlib import Path

try:
    import pymupdf
except ImportError:  # older wheels expose the same API as fitz
    import fitz as pymupdf

# Text that must not appear anywhere in the PDF (case-insensitive).
FORBIDDEN = [
    r'geunsik', r'leemgs', r'\bG\.\s*Lim\b', r'\bLim,\s*G', r'@gmail\.com', r'@naver\.com',
    r'github\.com/leemgs', r'semantos', r'\bAAAI\b', r'openreview\.net/forum',
    r'/home/[a-z][\w.-]*', r'/Users/\w+', r'submission\s+4088', r'claude-session',
]
# Allowed document-info values: the tools, never a person or an organisation.
ALLOWED_INFO = {'creator': {r'LaTeX with hyperref', r''},
                'producer': {r'pdfTeX-[\d.]+', r'xdvipdfmx \([\d.]+\)', r''},
                'title': {r''}, 'author': {r''}, 'subject': {r''}, 'keywords': {r''}}
DATE = re.compile(r"^D:(\d{14})(Z|[+-]\d{2}'?\d{2}'?)?$")


def check(path):
    problems = []
    doc = pymupdf.open(path)
    text = '\n'.join(page.get_text() for page in doc)
    for pattern in FORBIDDEN:
        for match in re.finditer(pattern, text, re.I):
            line = text[max(0, match.start()-40):match.end()+40].replace('\n', ' ')
            problems.append(f'text matches /{pattern}/: ...{line}...')
    info = doc.metadata or {}
    for key, allowed in ALLOWED_INFO.items():
        value = (info.get(key) or '').strip()
        if not any(re.fullmatch(p, value) for p in allowed):
            problems.append(f'metadata {key}={value!r} is not one of {sorted(allowed)}')
    date = info.get('creationDate') or ''
    m = DATE.match(date)
    if not m:
        problems.append(f'metadata creationDate={date!r} is not a PDF date')
    elif m.group(2) not in ('Z', "+00'00'", '+0000', "-00'00'", '-0000'):
        problems.append(f'metadata creationDate={date!r} is not UTC; build with TZ=UTC and SOURCE_DATE_EPOCH')
    for page in doc:
        for link in page.get_links():
            uri = link.get('uri') or ''
            if 'leemgs' in uri or 'anonymous.4open' in uri:
                problems.append(f'identifying link: {uri}')
    links = sorted({l.get('uri') for p in doc for l in p.get_links() if l.get('uri')})
    print(f'{path}: {doc.page_count} pages, {len(links)} distinct links, '
          f'creationDate {date}, creator {info.get("creator")!r}')
    return problems


def main():
    paths = [Path(p) for p in sys.argv[1:]] or [Path('main.pdf')]
    problems = []
    for p in paths:
        problems += [f'{p}: {m}' for m in check(p)]
    for m in problems:
        print(f'FAIL  {m}')
    if problems:
        sys.exit(1)
    print('anonymous: text, metadata and links clean')


if __name__ == '__main__':
    main()
