HUGO ?= hugo
PYTHON ?= python3
THEME_DIR ?= ../oink
BIND ?= 127.0.0.1
PORT ?= 1340
CHECK_DIR ?= $(or $(TMPDIR),/tmp)/mimus-site-check

ENV_PINNED = env -u HUGO_MODULE_REPLACEMENTS GOWORK=off HUGO_MODULE_WORKSPACE=off

.PHONY: dev serve drafts build check

# Preview against a sibling ../oink checkout (theme development only).
dev:
	GOWORK=off HUGO_MODULE_WORKSPACE=off HUGO_MODULE_REPLACEMENTS='github.com/pgsty/oink -> $(abspath $(THEME_DIR))' $(HUGO) server --renderToMemory --bind $(BIND) --port $(PORT)

# Preview with the pinned OINK release.
serve:
	$(ENV_PINNED) $(HUGO) server --renderToMemory --bind $(BIND) --port $(PORT)

# Preview including draft placeholders (pages still waiting for migration).
drafts:
	$(ENV_PINNED) $(HUGO) server --renderToMemory --buildDrafts --bind $(BIND) --port $(PORT)

build:
	$(ENV_PINNED) $(HUGO) --cleanDestinationDir --gc --minify --environment production --printPathWarnings

# Strict build into a temporary directory, then site checks. No product tests.
check:
	$(ENV_PINNED) $(HUGO) --cleanDestinationDir --gc --minify --environment production \
		--printPathWarnings --printI18nWarnings --destination "$(CHECK_DIR)"
	$(PYTHON) scripts/check_site.py --public "$(CHECK_DIR)"
