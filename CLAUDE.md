# CLAUDE.md — Mini Road Atlas

Portfolio project for Agus (Data Engineer, **new to GIS**): an automated pipeline from
public data (US Census TIGER + OpenStreetMap) to a Letter-size road atlas PDF, with one
style template and one command, `make atlas`.
**`docs/PRD.md` is the reference. Ask before deviating from it.**
Phase prompts: `docs/PROMPTS.md`. One phase per session; stop after each phase.

## Context
- Host: Ubuntu 26.04, Docker 29.10.1, Compose 5.8.1, i3-10100 4C/8T, 16 GB RAM.
- Host Python is **not** used for the project; everything runs in containers.
  Exception: native **QGIS desktop** for designing the template (GUI).
- Regions in order RI → CT → MA. Vermont only to prove "add a region via config" (Phase 4).
- Containers: `postgis`, `etl` (Python + GDAL + osmium), `qgis` (`qgis/qgis`, headless).
- Working CRS: `atlas.crs` in config, EPSG:26986 (PRD said 5070; changed for north-up pages,
  docs/DECISIONS.md D8). Single source of truth for pages: `carto.atlas_pages` (PRD §8).

## Working rules
1. **Check official docs before writing config** or using a URL/data column. In reports,
   mark **[dicek: source]** vs **[asumsi]**. PRD items marked [asumsi] must be verified on
   first use; if wrong, tell Agus and propose a PRD correction. Log checks in `docs/VERIFICATION.md`.
2. **Never invent data, numbers or features.** Numbers in README/docs come from real runs
   (with date). Unavailable data is written down as a limitation.
3. **Pin all versions** (Docker images by tag + digest, pip with `==`, apt with `=`).
4. **Secrets:** `.env`, `.pgpass`, `secrets/*` are git-ignored; `.env.example` is provided;
   gitleaks pre-commit hook (`make hooks`, `make secret-scan`).
5. **Push only when Agus asks** (remote: `github.com/ErrorNginx/mini-road-atlas`, public).
   Commit messages in English. **No Claude/AI attribution** in commits or PRs
   (no `Co-Authored-By` trailer): Agus is the only author of this portfolio.
6. Raw downloads go to `data/raw/` (git-ignored) with `manifest.json` (URL, size, sha256,
   download time). Downloads are **idempotent**: skip files whose sha256 matches.
7. Every SQL lives in a numbered file in `etl/sql/`; no lost ad-hoc queries. Transforms are
   idempotent (`DROP ... IF EXISTS` is fine in schema `carto`, which is derived and rebuildable).
   Schema `raw` is only replaced by the load stage.
8. **Ask first** before: deleting Docker volumes, `docker system prune`, deleting `data/raw/`,
   or changing `qgis/atlas_template.qgz` once Agus has edited it in the GUI.
9. Agus is learning GIS: when introducing a new concept (CRS, SRID, MTFCC, labeling engine,
   atlas coverage, …) give a **1–3 sentence explanation with an analogy in the report**, not in code.
10. After each phase: **stop**, summarise, give verification commands, wait for "lanjut".
11. Reports in **Bahasa Indonesia**. Code, comments, file names, README and docs in **English**.

## End-of-session report (Bahasa Indonesia)
1. Files created/changed. 2. Pinned versions + sources ([dicek] vs [asumsi]).
3. Verification & test results (real numbers). 4. New GIS concepts (1–3 sentences + analogy).
5. Decisions needing approval, risks, unfinished items. 6. Proposed PRD corrections.
7. `git` commands / what was committed and pushed.

## Practical notes
- `make help` lists targets. `make up` before anything that needs the database.
- Run Python/pytest via `make test` / `docker compose run --rm etl ...` (PYTHONPATH=/work).
- Create bind-mount dirs before `docker compose run` (Makefile does it), otherwise Docker
  creates them owned by root.
- QGIS version must be identical on host and in Docker (`make versions`).
