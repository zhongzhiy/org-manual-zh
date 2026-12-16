.PHONY: all build validate assemble texi html pdf verify serve clean

all: build

build: validate assemble texi html verify

pdf: texi assets/pdf.css scripts/build_pdf.py
	python3 scripts/build_pdf.py

validate:
	@python3 -c 'import json, subprocess, sys; m=json.load(open("chunks/manifest.json")); errs=sum(subprocess.run(["python3","scripts/validate_chunk.py","chunks/en/"+x["file"],"chunks/zh/"+x["file"]]).returncode!=0 for x in m); sys.exit(1 if errs else 0)'

assemble:
	python3 scripts/assemble_manual.py

texi: doc/org-manual.org doc/doc-setup.org doc/fdl.org scripts/build_manual.el
	emacs --batch -l scripts/build_manual.el doc/org-manual.org doc/org.texi

html: texi assets/manual.css assets/search.js scripts/postprocess_html.py
	rm -rf site && mkdir -p site
	makeinfo --html --number-sections \
		-c NODE_NAME_IN_INDEX=0 \
		-c NODE_NAME_IN_MENU=0 \
		-c XREF_USE_NODE_NAME_ARG=0 \
		--css-ref="manual.css" \
		-o site doc/org.texi
	python3 scripts/postprocess_html.py site

verify:
	python3 scripts/verify_site.py site

serve:
	@echo "Previewing at http://localhost:8000"
	python3 -m http.server 8000 --directory site

clean:
	rm -rf build doc/org.texi doc/*.info
