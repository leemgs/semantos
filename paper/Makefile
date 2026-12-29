# SemantOS ACL 2027 paper build.
#
# `make` builds main.pdf (the anonymous review version) from main.tex using the
# official ACL style files (acl.sty / acl_natbib.bst). Reference URLs are
# clickable links; ACL permits hyperref, so no separate link-check build is needed.
#
# pdflatex is run until the cross-reference file stops changing, because a fixed
# number of passes is not always enough: when a float moves, a third pass can
# still write a page reference that only the fourth pass resolves, which leaves
# stale \ref numbers in the PDF with no warning at the end of the build.
#
# The build is reproducible and its metadata is anonymous: TZ=UTC with a fixed
# SOURCE_DATE_EPOCH (the last commit that touched this directory) makes pdfTeX
# stamp a UTC date, so the PDF does not record the authors' time-zone offset and
# the same sources give a byte-stable timestamp. `make check` re-verifies this.

LATEX  = pdflatex -interaction=nonstopmode -halt-on-error
BIBTEX = bibtex
TECTONIC ?= tectonic
SRC    = $(wildcard *.tex) reference-data.bib acl.sty acl_natbib.bst \
         $(wildcard figures/*)
MAXPASS = 5

# Reproducible, UTC-stamped metadata (see the header comment).
export TZ := UTC
export FORCE_SOURCE_DATE := 1
SOURCE_DATE_EPOCH ?= $(shell git log -1 --format=%ct -- . 2>/dev/null || date +%s)
export SOURCE_DATE_EPOCH

.PHONY: all check clean pubcheck release tectonic

all: main.pdf

# Alternative build with Tectonic (runs BibTeX itself); useful when pdflatex
# and bibtex are not installed. Writes main.pdf and main.log in this directory.
tectonic:
	$(TECTONIC) --keep-logs main.tex

main.pdf: $(SRC)
	$(LATEX)  main.tex
	$(BIBTEX) main
	@pass=0; prev=""; \
	while [ $$pass -lt $(MAXPASS) ]; do \
	  pass=$$((pass+1)); \
	  pre=$$(cat main.aux 2>/dev/null); \
	  $(LATEX) main.tex > /dev/null 2>&1 || { echo "pdflatex failed; see main.log"; exit 1; }; \
	  post=$$(cat main.aux 2>/dev/null); \
	  if [ "$$pre" = "$$post" ]; then break; fi; \
	done; \
	echo "pdflatex passes: $$pass"; \
	grep -q "Warning: There were undefined references" main.log && { echo "undefined references"; exit 1; }; \
	grep -q "Label(s) may have changed" main.log && { echo "cross-references still unstable"; exit 1; }; \
	true

check: main.pdf
	@! grep -qE "Overfull \\\\hbox" main.log || (echo "overfull boxes:"; grep -E "Overfull \\\\hbox" main.log; false)
	@! grep -qE "Citation .* undefined|Reference .* undefined" main.log || (echo "undefined citations or references"; false)
	@python3 ../scripts/check_pdf_anonymity.py main.pdf
	@echo "format checks passed"

# The official ACL pubcheck on a [final] build of the same sources: the review
# and final modes differ in the header, so the released version is checked too.
pubcheck:
	@tmp=$$(mktemp -d); cp *.tex *.bib *.sty *.bst $$tmp/; cp -r figures $$tmp/; \
	sed -i 's/\\usepackage\[review\]{acl}/\\usepackage[final]{acl}/' $$tmp/main.tex; \
	( cd $$tmp && $(LATEX) main.tex >/dev/null 2>&1; $(BIBTEX) main >/dev/null 2>&1; \
	  $(LATEX) main.tex >/dev/null 2>&1; $(LATEX) main.tex >/dev/null 2>&1 ); \
	python3 -c "import aclpubcheck" 2>/dev/null && python3 -m aclpubcheck -p long $$tmp/main.pdf || \
	  echo "aclpubcheck is not installed: pip install aclpubcheck, then rerun 'make pubcheck'"; \
	rm -rf $$tmp

# Anonymous supplementary release (excludes the internal notes and renames the
# project). Needs the repository root, not this directory.
release:
	cd .. && python3 scripts/make_anonymous_release.py --out ../anon-release/semantos --zip

clean:
	rm -f main.aux main.bbl main.blg main.log main.out
