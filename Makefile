# Mini Road Atlas — one entry point for every step. Run `make help`.
SHELL := /bin/bash
.ONESHELL:
.SHELLFLAGS := -eu -o pipefail -c
.DEFAULT_GOAL := help

COMPOSE   := docker compose
# mkdir first: otherwise Docker creates missing bind-mount dirs owned by root.
DIRS      := mkdir -p data/raw output/preview &&
RUN_ETL   := $(DIRS) $(COMPOSE) run --rm -T etl
RUN_QGIS  := $(DIRS) $(COMPOSE) --profile qgis run --rm -T qgis
TIMED     := scripts/timed.sh output/build_log.txt

.PHONY: help build up down ps logs psql versions config-check download load transform \
        data template render assemble qa atlas clean clean-all test secret-scan hooks

help: ## List targets
	@grep -hE '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk -F':.*?## ' '{printf "  %-13s %s\n", $$1, $$2}'

# ---------------------------------------------------------------- stack
build: ## Build the etl (and, once pinned, qgis) images
	$(COMPOSE) build etl
	if grep -q 'QGIS_TAG: AWAITING-APPROVAL' docker-compose.yml; then
	  echo "NOTE: qgis image not built: QGIS version not pinned yet (docs/VERIFICATION.md §1)."
	else
	  $(COMPOSE) --profile qgis build qgis
	fi

up: ## Start PostGIS (waits until healthy)
	mkdir -p data/raw output/preview
	$(COMPOSE) up -d --wait postgis

down: ## Stop containers (keeps the database volume)
	$(COMPOSE) --profile qgis down

ps: ## Show containers
	$(COMPOSE) --profile qgis ps -a

logs: ## Tail PostGIS logs
	$(COMPOSE) logs -f --tail=100 postgis

psql: ## Interactive psql inside the postgis container
	$(COMPOSE) exec postgis sh -c 'psql -U "$$POSTGRES_USER" -d "$$POSTGRES_DB"'

versions: ## Print tool versions; fail if host QGIS != container QGIS
	scripts/versions.sh

config-check: ## Validate config/regions.yaml
	$(RUN_ETL) python -m etl.py.config

# ---------------------------------------------------------------- pipeline
download: ## 01: download raw data for enabled regions (idempotent)
	$(RUN_ETL) python -m etl.py.download

load: ## 02: load raw data into PostGIS schema raw (ogr2ogr, osmium)
	$(RUN_ETL) etl/load.sh

transform: ## 03: build schema carto (SQL in etl/sql + etl/py/pages.py)
	$(RUN_ETL) python -m etl.py.transform

data: ## download + load + transform, timed
	mkdir -p output
	$(TIMED) download $(MAKE) --no-print-directory download
	$(TIMED) load $(MAKE) --no-print-directory load
	$(TIMED) transform $(MAKE) --no-print-directory transform

template: ## Regenerate qgis/atlas_template.qgz from qgis/bootstrap_template.py (needs FORCE=1; overwrites GUI edits!)
	[ "$(FORCE)" = "1" ] || { echo "Refusing: this overwrites qgis/atlas_template.qgz. Re-run with FORCE=1 only if it has no GUI edits."; exit 1; }
	$(RUN_QGIS) python3 /work/qgis/bootstrap_template.py --force

render: ## 04: validate the template, then render every page with headless QGIS
	$(RUN_QGIS) python3 /work/qgis/check_template.py
	$(RUN_QGIS) python3 /work/render/render_atlas.py
	$(RUN_ETL) python -m etl.py.printed_labels

assemble: ## 05: cover, index, legend, sources + map pages -> output/atlas.pdf
	$(RUN_ETL) python -m render.assemble_pdf

qa: ## 06: output QA on output/atlas.pdf -> output/qa_report.json
	$(RUN_ETL) pytest -q -p no:cacheprovider tests/test_output.py --qa-report output/qa_report.json

atlas: ## data + render + assemble + qa, each stage timed in output/build_log.txt
	mkdir -p output
	echo "=== make atlas $$(date -Iseconds) ===" >> output/build_log.txt
	$(TIMED) data $(MAKE) --no-print-directory data
	$(TIMED) render $(MAKE) --no-print-directory render
	$(TIMED) assemble $(MAKE) --no-print-directory assemble
	$(TIMED) qa $(MAKE) --no-print-directory qa

test: ## Run pytest in the etl container
	$(RUN_ETL) pytest -q -p no:cacheprovider tests

# ---------------------------------------------------------------- cleanup
clean: ## Remove build outputs (keeps output/preview and data/raw); drop derived schemas
	find output -mindepth 1 -maxdepth 1 ! -name preview -exec rm -rf {} +
	if $(COMPOSE) ps --status running --services 2>/dev/null | grep -qx postgis; then
	  $(COMPOSE) exec -T postgis sh -c 'psql -v ON_ERROR_STOP=1 -q -U "$$POSTGRES_USER" -d "$$POSTGRES_DB" -c "DROP SCHEMA IF EXISTS carto CASCADE; DROP SCHEMA IF EXISTS raw CASCADE;"'
	  echo "Dropped schemas carto and raw."
	else
	  echo "postgis not running: database left untouched."
	fi

clean-all: ## clean + delete the database volume AND data/raw (asks first)
	read -r -p "Delete the PostGIS volume and ALL downloaded data in data/? Type 'yes': " ans
	[ "$$ans" = "yes" ] || { echo "Aborted."; exit 1; }
	$(MAKE) --no-print-directory clean
	$(COMPOSE) --profile qgis down -v
	find data -mindepth 1 -delete
	echo "Removed database volume and data/."

# ---------------------------------------------------------------- hygiene
hooks: ## Enable the repo's git hooks (gitleaks secret scan on commit)
	git config core.hooksPath .githooks
	echo "core.hooksPath -> .githooks"

secret-scan: ## Scan the whole git history and working tree for secrets
	scripts/secret-scan.sh all
