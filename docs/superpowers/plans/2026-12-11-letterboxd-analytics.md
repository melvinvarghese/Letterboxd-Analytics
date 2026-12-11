# Letterboxd Analytics Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a reusable GitHub template that imports a user's Letterboxd history, incrementally syncs RSS diary entries, and publishes a polished personal analytics dashboard on GitHub Pages.

**Architecture:** Python processes the Letterboxd export, RSS feed, TMDB metadata and analytics during GitHub Actions. A persistent JSON database is committed to the user's repository; a static HTML/CSS/JavaScript dashboard is deployed to Pages, with browser-side filtering and visual exploration.

**Tech Stack:** Python 3.12 standard library for ZIP/CSV/XML/JSON/network processing; Node.js 22 built-in test runner for browser-side modules; semantic HTML, CSS and vanilla JavaScript; GitHub Actions and GitHub Pages. Keep runtime dependencies minimal and avoid a frontend bundler unless implementation evidence requires one.

**Spec:** `docs/superpowers/specs/2026-12-11-letterboxd-analytics-design.md`

## Global Constraints

- Hosting and automation must use GitHub Pages and GitHub Actions without paid backend services.
- The dashboard is public when using free GitHub Pages with a public personal repository.
- The raw export ZIP remains in public Git history even if deleted in a later commit; warn users before upload.
- Store credentials only in GitHub Actions Secrets: `TMDB_API_KEY` and `LETTERBOXD_RSS_URL`.
- Never expose secrets in frontend assets, committed configuration, workflow logs or generated data.
- Preserve historical records when the RSS feed only exposes a limited recent window.
- Import and RSS sync must be idempotent; transient API failures must not erase existing data.
- Support desktop and mobile, keyboard navigation, accessible contrast and reduced-motion preferences.
- Do not push application code to `main` without the user's approval; build and verify locally or in a proposed branch first.

## Review Focus

- ZIPs with missing optional CSV files, unexpected column order, empty rows or malformed rows must produce useful diagnostics without discarding valid records; test importer resilience.
- RSS feeds with duplicate items, changed item order, missing optional fields or malformed XML must not duplicate or erase diary history; test RSS parsing and idempotent merge.
- TMDB timeouts, rate limits, missing matches and invalid credentials must preserve existing records and report recoverable errors; test enrichment failure paths.
- Empty libraries, very large libraries and films without posters/ratings must render usable UI without broken layouts; test dashboard data states and responsive layouts.
- Public-repository exposure and secrets accidentally present in generated files/logs are high-impact risks; test secret redaction and ensure privacy warnings appear before import instructions.

---

## Planned File Structure

- `scripts/letterboxd/models.py` — canonical film and diary-entry data structures and stable identifiers.
- `scripts/letterboxd/importer.py` — ZIP and CSV parsing, column normalisation and import diagnostics.
- `scripts/letterboxd/rss.py` — RSS parsing, feed item normalisation and deduplication keys.
- `scripts/letterboxd/tmdb.py` — TMDB client, matching, enrichment and safe retry/error behavior.
- `scripts/letterboxd/store.py` — JSON database load, validation, merge and atomic save.
- `scripts/letterboxd/analytics.py` — precomputed aggregate statistics and timelines.
- `scripts/letterboxd/build.py` — orchestration for import/sync/build modes and staging the deployable `_site/` directory.
- `scripts/__init__.py` and `scripts/letterboxd/__init__.py` — package markers.
- `tests/python/` — standard-library unit and integration tests.
- `index.html` — dashboard shell and semantic page regions.
- `assets/css/styles.css` — responsive visual system and components.
- `assets/js/app.js` — application bootstrap and navigation.
- `assets/js/data.js` — load and validate generated data.
- `assets/js/library.js` — film library filtering, sorting and search.
- `assets/js/charts.js` — interactive SVG/CSS chart rendering.
- `tests/js/` — Node built-in test-runner tests for browser-side pure functions.
- `data/library.json` — persistent canonical dataset.
- `data/analytics.json` — generated aggregate statistics.
- `imports/README.md` — explains where the initial export ZIP is placed; no sample personal data.
- `.github/workflows/build-deploy.yml` — manual initial build/refresh, scheduled RSS sync, and Pages deployment.
- `docs/SETUP.md` — template setup and configuration.
- `docs/PRIVACY.md` — public-data, Git history and credential warnings.
- `docs/DATA-MODEL.md` — canonical data format and source-field mapping.
- `README.md` — project overview, template usage and quick links.

## Task 1: Establish project skeleton and data contracts

**Files:**
- Create: `scripts/letterboxd/__init__.py`
- Create: `scripts/letterboxd/models.py`
- Create: `scripts/letterboxd/store.py`
- Create: `data/library.json`
- Create: `data/analytics.json`
- Create: `tests/python/test_models.py`
- Create: `tests/python/test_store.py`
- Create: `docs/DATA-MODEL.md`

**Interfaces:**
- `DiaryEntry`: stable `entry_id`, `film_id`, `watched_date`, optional rating/review/review_id/source fields.
- `Film`: stable `film_id`, title, optional release year, Letterboxd URI/slug, TMDB ID, poster/backdrop paths and enrichment fields.
- `load_database(path) -> Database`, `save_database(database, path) -> None`, `merge_database(existing, incoming) -> Database`.
- Use ISO 8601 dates where known; represent missing optional values as null/omitted values, never invented placeholders.

- [ ] **Step 1: Write failing model tests** for stable IDs, optional fields, serialization round trips and invalid records.
- [ ] **Step 2: Run** `python -m unittest discover -s tests/python -v`; confirm the new model tests fail before implementation.
- [ ] **Step 3: Implement** canonical dataclasses/typed structures and JSON serialization in `models.py`.
- [ ] **Step 4: Write failing store tests** for missing database, malformed JSON, atomic writes and idempotent merges.
- [ ] **Step 5: Implement** `load_database`, `save_database` and `merge_database` in `store.py`; save through a temporary file and atomic replacement.
- [ ] **Step 6: Run** `python -m unittest discover -s tests/python -v`; confirm all Task 1 tests pass.
- [ ] **Step 7: Commit** with message `feat: define persistent Letterboxd data model`.

## Task 2: Import Letterboxd export ZIP

**Files:**
- Create: `scripts/letterboxd/importer.py`
- Create: `tests/python/test_importer.py`
- Modify: `scripts/letterboxd/models.py` only if a tested export field requires a documented model extension.
- Test fixtures: small synthetic ZIP/CSV fixtures under `tests/fixtures/`; never commit real user exports.

**Interfaces:**
- Consumes: Task 1 `Film`, `DiaryEntry`, `Database`.
- Produces: `parse_export_zip(zip_path) -> ImportResult`; the initial archive path is `imports/letterboxd-export.zip`; `ImportResult` contains films, diary entries, warnings and source counts.
- Recognise available Letterboxd export files by filename and CSV headers rather than assuming every file exists.

- [ ] **Step 1: Write failing tests** for diary CSV rows containing watched dates, ratings and reviews, plus watched.csv fallback; include missing optional files, reordered headers, UTF-8 BOM, blank rows, duplicate rows, edited reviews and malformed rows. Separate ratings/watchlist exports are not imported as diary entries.
- [ ] **Step 2: Run** `python -m unittest discover -s tests/python -p 'test_importer.py' -v`; confirm expected failures.
- [ ] **Step 3: Implement** safe ZIP inspection (reject path traversal), CSV decoding and normalisation in `importer.py`.
- [ ] **Step 4: Add a regression test** proving a malformed optional file does not discard valid diary entries from other files.
- [ ] **Step 5: Run** `python -m unittest discover -s tests/python -p 'test_importer.py' -v` and the full Python suite; confirm pass.
- [ ] **Step 6: Commit** with message `feat: import Letterboxd export archives`.

## Task 3: TMDB enrichment

**Files:**
- Create: `scripts/letterboxd/tmdb.py`
- Create: `tests/python/test_tmdb.py`

**Interfaces:**
- Consumes: Task 1 `Film` records and the `TMDB_API_KEY` environment variable.
- Produces: `enrich_films(films, api_key, client=None) -> EnrichmentResult`.
- Persist TMDB IDs and returned metadata; store image paths, not API credentials or authenticated request URLs.
- Inject a fake client in tests so tests never require network access or a real key.

- [ ] **Step 1: Write failing tests** for title/year matching, existing TMDB IDs, no match, missing key, timeout, rate limit and malformed response.
- [ ] **Step 2: Run** `python -m unittest discover -s tests/python -p 'test_tmdb.py' -v`; confirm expected failures.
- [ ] **Step 3: Implement** a small standard-library HTTP client with timeout, bounded retry for transient responses and explicit error classification.
- [ ] **Step 4: Add a regression test** confirming enrichment failure leaves existing film metadata unchanged.
- [ ] **Step 5: Run** `python -m unittest discover -s tests/python -p 'test_tmdb.py' -v` and the full Python suite; confirm pass.
- [ ] **Step 6: Commit** with message `feat: enrich film metadata with TMDB`.

## Task 4: RSS parsing and incremental sync

**Files:**
- Create: `scripts/letterboxd/rss.py`
- Create: `tests/python/test_rss.py`
- Modify: `scripts/letterboxd/store.py` only for a tested merge requirement.

**Interfaces:**
- Consumes: Letterboxd RSS URL from `LETTERBOXD_RSS_URL`; existing Task 1 database.
- Produces: `fetch_rss_entries(feed_url, client=None) -> list[RSSItem]`, where each item contains its normalised `Film` and `DiaryEntry`; `sync_rss(existing, feed_entries) -> SyncResult` returns the merged database and IDs of newly seen records. RSS entries retain the feed GUID as their stable ID; export diary IDs are based on film, watched date and rewatch flag so edited review text updates the same record.
- Use stable RSS GUID when available; otherwise derive a deterministic key from feed URL/item link, film identity and watched date.
- Do not infer that an absent item has been deleted; RSS is a limited incremental source.

- [ ] **Step 1: Write failing tests** for valid feed, duplicates, missing GUID, optional fields, reordered feed items, malformed XML and network errors.
- [ ] **Step 2: Run** `python -m unittest discover -s tests/python -p 'test_rss.py' -v`; confirm expected failures.
- [ ] **Step 3: Implement** RSS parsing using Python XML facilities and safe feed item normalisation.
- [ ] **Step 4: Implement** idempotent sync against the persistent database.
- [ ] **Step 5: Add a regression test** proving repeated sync runs do not duplicate records and a short feed does not erase older history.
- [ ] **Step 6: Run** `python -m unittest discover -s tests/python -p 'test_rss.py' -v` and the full Python suite; confirm pass.
- [ ] **Step 7: Commit** with message `feat: sync new Letterboxd diary entries from RSS`.

## Task 5: Analytics aggregation and build orchestration

**Files:**
- Create: `scripts/letterboxd/analytics.py`
- Create: `scripts/letterboxd/build.py`
- Create: `tests/python/test_analytics.py`
- Create: `tests/python/test_build.py`

**Interfaces:**
- Consumes: canonical Task 1 database, optional Task 3 enrichment and Task 4 sync results.
- Produces: `calculate_analytics(database, as_of_date) -> dict`; `run_build(mode, paths, env) -> BuildResult`.
- Modes: `import` (process uploaded ZIP, merge and enrich), `sync` (RSS merge and enrich new films), `build` (recalculate output only).
- Analytics include total diary entries, distinct films, estimated runtime where available, average rating, rating distribution, activity by month/year, genre/director/country/decade aggregates and top films.
- Keep all aggregates derived from source records; do not overwrite source facts with calculated values.

- [ ] **Step 1: Write failing analytics tests** using synthetic data for empty libraries, multiple watches, unrated films, missing runtime and calendar boundaries.
- [ ] **Step 2: Run** `python -m unittest discover -s tests/python -p 'test_analytics.py' -v`; confirm expected failures.
- [ ] **Step 3: Implement** deterministic aggregation in `analytics.py`.
- [ ] **Step 4: Write failing orchestration tests** for import, sync, build-only, missing secrets and partial API failure using fake clients.
- [ ] **Step 5: Implement** CLI entry point `python -m scripts.letterboxd.build --mode {import|sync|build}` and structured, secret-safe diagnostics.
- [ ] **Step 7: Add a regression test** for staging the static site and verify `_site/` contains the dashboard, assets and generated data.\n- [ ] **Step 8: Run** all Python tests; confirm pass.
- [ ] **Step 9: Commit** with message `feat: calculate cinema analytics and orchestrate builds`.

## Task 6: Editorial dashboard and interactive analytics

**Files:**
- Create: `index.html`
- Create: `assets/css/styles.css`
- Create: `assets/js/app.js`
- Create: `assets/js/data.js`
- Create: `assets/js/library.js`
- Create: `assets/js/charts.js`
- Create: `tests/js/data.test.js`
- Create: `tests/js/library.test.js`
- Create: `package.json` with test script only; no runtime dependencies.

**Interfaces:**
- Consumes: `data/library.json` and `data/analytics.json` produced by Task 5.
- Produces: responsive Home/Overview, Cinematic DNA and Film Library views. Use relative asset and data URLs so the site works both at a project Pages path (for example, `username.github.io/repository/`) and with a custom domain.
- Export pure functions for data validation, filtering, sorting and chart-series preparation so Node's built-in test runner can test them.
- Use accessible SVG/CSS charts and native browser APIs; no chart framework or bundler by default.

- [ ] **Step 1: Write failing Node tests** for empty data, missing poster, filters, sort stability, search matching and chart-series preparation.
- [ ] **Step 2: Run** `node --test tests/js/*.test.js`; confirm expected failures.
- [ ] **Step 3: Implement** pure data and library functions in `data.js` and `library.js`.
- [ ] **Step 4: Implement** semantic page structure and editorial visual system in `index.html` and `styles.css`: deep charcoal surfaces, green accent, warm typography, poster-led sections and responsive navigation.
- [ ] **Step 5: Implement** chart rendering and application bootstrap in `charts.js` and `app.js`.
- [ ] **Step 6: Add tests** for keyboard-operable controls, missing artwork fallback, empty state and reduced-motion CSS behavior (static assertions where appropriate).
- [ ] **Step 7: Run** Node tests and verify the staged `_site/` output locally at narrow mobile and desktop widths; check console errors, keyboard navigation and contrast.
- [ ] **Step 8: Commit** with message `feat: build cinematic analytics dashboard`.

## Task 7: GitHub Actions and Pages deployment

**Files:**
- Create: `.github/workflows/build-deploy.yml`
- Create: `.gitignore`
- Create: `imports/README.md`
- Modify: `scripts/letterboxd/build.py` only if workflow integration requires a tested CLI adjustment.

**Interfaces:**
- Consumes: Task 5 build modes; Task 6 static site; uploaded archive at `imports/letterboxd-export.zip`; repository secrets `TMDB_API_KEY` and `LETTERBOXD_RSS_URL`.
- Produces: one workflow supporting manual import/build/refresh and scheduled daily RSS sync, persistent database commit and Pages deployment.
- Default schedule proposal: `30 1 * * *` UTC (07:00 IST); document that GitHub scheduling is best-effort and users can change the cron expression.
- Grant only the required workflow permissions: contents write for persistent data commit, pages write and id-token write for Pages deployment.
- Prevent overlapping runs with workflow concurrency; do not expose secrets in logs.

- [ ] **Step 1: Add workflow validation checks** for YAML syntax, workflow triggers, permissions, secret references and deployment artifact path.
- [ ] **Step 2: Implement** manual workflow inputs for `import`, `sync` and `build`, plus daily scheduled `sync`.
- [ ] **Step 3: Implement** checkout, Python setup, tests, build, commit-only-if-data-changed and GitHub Pages artifact deployment.
- [ ] **Step 4: Add** an import cleanup step that removes the uploaded ZIP from the current working tree after successful processing; document that this does not remove the ZIP from Git history.
- [ ] **Step 5: Verify** the workflow has least-privilege permissions and does not print secret values.
- [ ] **Step 6: Run** YAML/static validation and all Python/Node tests; confirm pass.
- [ ] **Step 7: Commit** with message `ci: automate Letterboxd sync and Pages deployment`.

## Task 8: Onboarding, privacy and template readiness

**Files:**
- Create: `README.md`
- Create: `docs/SETUP.md`
- Create: `docs/PRIVACY.md`
- Modify: `imports/README.md`
- Modify: `index.html` only for final setup/help links and metadata.

**Interfaces:**
- Documents the end-to-end workflow: use template, upload ZIP, configure Actions Secrets, run initial import, enable Pages and access dashboard.
- Clearly distinguishes the TMDB API key and RSS URL setup from public configuration files.
- Prominently warns before ZIP upload that public repositories expose committed files and Git history retains deleted files.
- Includes troubleshooting for missing Pages deployment, failed workflow, invalid TMDB key, invalid RSS URL, no matching film metadata and empty dashboard.

- [ ] **Step 1: Draft** README quick start, setup guide, privacy guide and troubleshooting using exact UI labels and repository paths.
- [ ] **Step 2: Review** every instruction against the actual workflow and file layout; remove any step that is not implemented.
- [ ] **Step 3: Add** repository template readiness instructions and explain how each user maintains their own copy.
- [ ] **Step 4: Run** documentation link/path checks and the complete test suite.
- [ ] **Step 5: Commit** with message `docs: add setup privacy and troubleshooting guides`.

## Final Verification

- [ ] Run the full Python suite: `python -m unittest discover -s tests/python -v`.
- [ ] Run browser-module tests: `node --test tests/js/*.test.js`.
- [ ] Validate workflow YAML and inspect permissions/secrets handling.
- [ ] Run a synthetic end-to-end ZIP import, RSS sync and static build without real personal data or credentials.
- [ ] Confirm a second identical import/sync produces no duplicate records.
- [ ] Confirm TMDB/RSS secrets do not appear in `_site/`, committed data or logs.
- [ ] Inspect the dashboard at mobile and desktop widths; verify keyboard navigation and reduced motion.
- [ ] Confirm privacy warnings are visible before the ZIP upload instructions.
- [ ] Enable GitHub Pages and mark the repository as a template only after the user approves the finished implementation and public-data implications.
