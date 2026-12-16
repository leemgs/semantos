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

LATEX  = pdflatex -interaction=nonstopmode -halt-on-error
BIBTEX = bibtex
SRC    = $(wildcard *.tex) reference-data.bib acl.sty acl_natbib.bst \
         $(wildcard figures/*)
MAXPASS = 5

.PHONY: all check clean

all: main.pdf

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
	@echo "format checks passed"

clean:
	rm -f main.aux main.bbl main.blg main.log main.out
