# Football Analytics Portfolio — CLAUDE.md

Project source of truth. Read this first every session, then load linked docs on demand.

---

## Current Status (updated 2026-12-06)

**Where we are:** Phases 0–4 ✅ (4e, new data sources + 360, open since 2026-10-03), 5a ✅
(2026-11-12, a luck range per player), 5b ✅ (2026-12-06, negative result published), 8 ✅ ([live app](https://gpfootball-analytics-portfolio.streamlit.app),
the conclusions-first redesign of 2026-10), 9 ongoing; 6–7 not started. History:
[docs/PROGRESS.md](docs/PROGRESS.md) and PROGRESS_ARCHIVE.md; phases and backlog:
[docs/ROADMAP.md](docs/ROADMAP.md).

**Next session, start here (agreed order):**
1. **dbt expansion** (his notes, 2026-11-14; plan in ROADMAP.md, wild ideas): raw events →
   staging → marts with parity kept, one incremental model, dbt docs published, the app as an
   exposure; then README "The dbt layer". Step 1 is done (2026-11-14, PROGRESS.md):
   `python -m src.landing --all` lands the cache as Parquet; the shot features (Premier League)
   and the per-90 player tables (all nine StatsBomb leagues, 2,170 players) built in SQL equal
   the pandas ones. Step 2 done (2026-11-15): `int_player_match_actions` is incremental by
   match (`python -m tools.warehouse --persist`). Steps 3–4 done (2026-11-15): dbt docs on
   GitHub Pages (CI job `dbt-docs`, https://guipadinha.github.io/football-analytics-portfolio/),
   the app as an exposure. Step 5 done (2026-11-15): `src.app_data` reads the StatsBomb per-90
   tables from the marts (`src/warehouse_tables.py`; build `tools.warehouse --persist` first, or
   use `--from-pandas`). Step 6 done (2026-11-15): the xG training shots can come from the SQL features (`python -m src.pipeline --force --from-warehouse`).
   **Done 2026-12-06:** `src/similarity.py` split; the extraction half is `src/per90.py` (the
   pandas reference for the marts), the analysis half stays.
2. **Half-updated deploys:** fixed in code on 2026-11-14 (`src/freshness.py`), **proven on Cloud
   2026-12-06** (ML_TOOLING.md). Still check every new or changed page live after a push; if one
   breaks, reboot (share.streamlit.io, app, ⋮, Reboot) and reopen it.
3. **Phase 5b ✅ 2026-12-06** (Guilherme: publish the negative result). `python -m src.finishing`
   reruns it from the warehouse (~75 s) into `app_data/finishing.json`; How it works and README
   Module A show it. Rerun it after a change to the xG model or the La Liga landing.
4. **Understat is next (Guilherme, 2026-12-07)**, to test 5b beyond one club (with Understat's own
   xG as the baseline, since its shots lack first-time and pressure flags) and to add a new source to
   the warehouse. Step 1 is a pilot: one league-season landed and looked at, then his OK for the
   rest. **Blocked on 2026-12-07:** understat.com answered "We will come back soon" to every page,
   in curl and in real Chrome; no public notice found. Agreed: wait a few days, retry on 2026-12-10
   (Calendar); if still down, a Kaggle mirror (needs his API token). Wyscout shots rejected for xG on 10-17 (ML_LEARNING_LOG.md); MPG Stats parked (DATA.md).
5. **Keep-alive deadline:** GitHub pauses the scheduled keep-alive after 60 days without a commit.
   Count from the last push (Calendar reminder on 2027-02-01, from the 2026-12-06 push).

**Where things live:** working tree `G:\My Drive\Projetos\football-analytics-portfolio` (Google
Drive). **`.git` is deliberately outside Drive**, in `C:\dev\gitdirs\football-analytics-portfolio.git`
(the `.git` file in the root points there): inside Drive, the sync corrupted `.git/index` within
minutes. Don't move it back. Venv: `C:\Users\guilh\venvs\football-analytics-portfolio` (outside
Drive); run Python with `PYTHONDONTWRITEBYTECODE=1` so no `__pycache__` gets synced. Cache:
`$FAP_CACHE_DIR` = `C:\Users\guilh\fap-cache` (local only, re-downloadable). Fresh clone:
`git config core.hooksPath .githooks` once. Live app on Python 3.14, local 3.12, CI tests both.
The pre-Drive snapshot (2026-10-10) is in `OneDrive ISCTE (arquivo)\_snapshots` in Drive.
`local/` is git-ignored (2026-12-07): his local-only notes, e.g. `guiao_demo.md`, a copy of the
interview demo script whose master is a Google Doc in `Trabalho\Candidaturas`.

Key numbers: xG logistic test ROC-AUC **0.765** (EURO 2024, in-game shots only, penalty shootouts
dropped). Five more held-out tournaments rank as well (0.76–0.81): World Cup 2022 0.808, AFCON 2023
0.807, Women's World Cup 2023 0.777, Copa América 2024 0.763, Women's EURO 2025 0.763. EURO 2024 is
near the bottom, not "the floor". Similarity: K=4 per position group, silhouette ~0.22–0.26 (a
soft continuum) on the notebook's PL 2015/16 scope; the app's pool is 14 competitions and
3,794 players (2,170 StatsBomb + 1,624 Wyscout 2017/18, never mixed), league-normalised, with
goalkeepers clustered too. **2,911** players matched to a Transfermarkt market value (men's
competitions, ~98%, each confirmed at the right club).
*(xG/similarity numbers come from
[metrics.json](metrics.json) via `python -m src.metrics`. A doc-lint test fails the build if a
current-state doc drifts on the headline xG numbers, the per-tournament AUCs, the silhouette
range or the app-pool numbers, and `tests/test_app_data.py` checks the shipped app tables. `python -m src.pipeline` rebuilds data, models and outputs headless, and
`metrics.json` and the PNGs come out byte-identical on Python 3.12 and 3.14. `python -m
src.app_data` rebuilds the app's data separately, in ~3–5 min.)*

---

## What This Project Is

Player Evaluation Framework — two modules on StatsBomb/SkillCorner open data:
- **Module A — xG**: supervised binary classification. Logistic regression (recommended over GBM — honest non-win). Train: Leverkusen 2023/24 + PL 2015/16. Test: EURO 2024 (deliberate distribution shift).
- **Module B — Player similarity**: unsupervised K-means/PCA. Per-90 per position group (Defender/Mid/Forward on the notebook/pipeline's single-competition scope; the app's own pool also clusters Goalkeepers, own feature set, since 2026-07-13). "Players like X" nearest-neighbour lookup + radar charts, plus an external Transfermarkt market value matched by name (2026-07-14, men's competitions only).
- **Module C — PUP** (scoped only, not started): per-player performance-under-pressure KPI.

→ Module specs: [docs/MODULES.md](docs/MODULES.md) | Data sources: [docs/DATA.md](docs/DATA.md) | Owner/context: [docs/CONTEXT.md](docs/CONTEXT.md) | Product framing: [docs/FRAMEWORK.md](docs/FRAMEWORK.md)

---

## Repository Layout

```
app.py                   ← Streamlit entry: page frame + top navigation (`streamlit run app.py`)
views/                   ← one script per page (home, players, compare, leaderboard, build, how_it_works) + components.py (stylesheet, HTML builders, shot map) + data.py (cached loaders); reads app_data/, never downloads
LICENSE                  ← MIT, code only; the data keeps its providers' terms (README, "Data and licence")
requirements.txt         ← app runtime deps only (what Streamlit Cloud installs; no matplotlib)
requirements-dev.txt     ← + ingestion, truststore, matplotlib/mplsoccer, jupyter, pytest (includes requirements.txt)
requirements-warehouse.txt ← dbt-core + dbt-duckdb + duckdb, for warehouse/ only
warehouse/               ← dbt project on DuckDB: over app_data/ (stg_shots → player_xg, team_xg) and over the raw events, lineups and match sheets (→ int_shot_features, player_per90_outfield/_goalkeepers; local only); parity tests against the pandas tables
metrics.json             ← headline numbers, single source (`python -m src.metrics`)
src/
  config.py          ← named Dataset constants (competition/season ids, has_360, gender)
  net.py             ← download plumbing: OS trust store (truststore) + retry/backoff
  data_loader.py     ← StatsBomb + SkillCorner ingestion, per-match pickle cache
  wyscout.py         ← Wyscout 2017/18 public set: download, minutes, per-90 tables (own stat list)
  landing.py         ← cache pickles (events, lineups) + match sheets → Parquet, the raw layer dbt reads (`python -m src.landing`)
  features.py        ← xG feature engineering (distance, angle, assist type, flags)
  models.py          ← logistic pipeline, CV, calibration, GBM, player xG table
  per90.py           ← minutes, positions, action counts → per-90 tables (the pandas reference the dbt marts equal)
  similarity.py      ← feature sets, league normalisation, percentiles, clustering, lookalikes, PCA
  market_value.py    ← Transfermarkt entity resolution + valuation lookup
  visualisation.py   ← all charts (shot map, radar, calibration, PCA, ...)
  presentation.py    ← labels and formatters: stat names, popular_name, ordinals, market value
  narrative.py       ← rule-based sentences: a player's short version, Compare's verdict
  profile.py         ← what a page shows: player profile, Compare view, leaderboard table (pure, tested)
  findings.py        ← Home's four computed cards → app_data/findings.json (`python -m src.findings`)
  manifest.py        ← data provenance manifest (`python -m src.manifest`)
  metrics.py         ← writes metrics.json
  pipeline.py        ← headless rebuild: data → models → outputs → manifest/metrics
  app_data.py        ← writes app_data/*.parquet for the app (`python -m src.app_data`)
  warehouse_tables.py ← reads the dbt per-90 marts (persisted DuckDB) as app_data.py's StatsBomb tables
  freshness.py       ← app.py's stale-module guard: after a deploy, re-import changed shared code
app_data/                ← precomputed Parquet the app reads (small, committed)
notebooks/               ← 01 exploration, 02 xG model, 03 similarity (the teaching surface)
tests/                   ← pytest suite incl. AppTest smoke tests of every app page; conftest.py
outputs/                 ← pipeline PNGs, committed (README embeds them; pipeline is the only writer)
data/                    ← processed tables (gitignored) + manifest.json (committed); the per-match
                           cache is data/cache/, or $FAP_CACHE_DIR (outside Drive here)
docs/
  FRAMEWORK.md           ← what the tool is for (purpose, user, scope)
  ARCHITECTURE.md        ← import graph, data flow, pure/IO-split pattern
  PRODUCT_SPEC.md        ← the app as it is: views, panel→function map, UX decision log
  MODULES.md             ← Module A/B/C specs and results
  DATA.md                ← data sources, datasets, caveats, cache index
  ROADMAP.md             ← phase table (0–9) + milestones + per-phase task lists + backlog
  PROGRESS.md            ← recent session log (archived to PROGRESS_ARCHIVE.md above 150 lines)
  PROGRESS_ARCHIVE.md    ← full history, incl. the original S1–S9 build
  ML_LEARNING_LOG.md     ← ML/data gotchas and decisions
  ML_THEORY.md           ← textbook theory reference
  ML_TOOLING.md          ← Windows/environment gotchas (+ ML_TOOLING_ARCHIVE.md: obsolete ones)
  CONTEXT.md             ← owner, learning goals, career context
  img/                   ← screenshots of the live app that the README embeds (taken with tools/screenshot.py)
  redesign-2026-10/      ← mock-ups of the conclusions-first redesign (Home, Player, Compare): Claude Design source files, exported 2026-11-12, kept for reference
tools/warehouse.py           ← dbt build (models + tests) in memory, run from the repo root; target/logs go to the temp folder, not the Drive; --persist keeps a DuckDB file in $FAP_CACHE_DIR (incremental runs); --docs DIR writes the docs site
tools/screenshot.py          ← opens a (live or local) app page in headless Chrome, wakes it if asleep, screenshots it: the after-push check and the keep-alive
.github/workflows/tests.yml  ← CI: pytest on 3.12 + 3.14, an app-runtime-only smoke job (3.14), and the dbt build (3.12), and the dbt docs site to GitHub Pages
.github/workflows/keepalive.yml ← visits the live app every 4 hours so it never sleeps (Streamlit Cloud: 12 hours without traffic)
.githooks/pre-commit         ← enforces the doc-log rule below
.streamlit/config.toml       ← app theme
pytest.ini                   ← testpaths + no .pytest_cache (the working tree is cloud-synced)
.gitattributes               ← LF everywhere; notebooks excluded from GitHub's language bar
.devcontainer/               ← Codespaces config (Python 3.12), added by Streamlit Cloud's "edit in Codespaces"
```

---

## Session Workflow

**Git:** the CLI is used directly. Commit only when Guilherme asks, and when he does, commit **and push** (no separate confirmation). When executing a plan he approved, make one commit + push per plan item so history stays organised. Every push redeploys the live app, so verify before pushing. Never force-push; prefer new commits over amending.
**After every push, check both and report them** (Guilherme, 2026-10-17: cheap, always do it):
the CI run (`gh` isn't installed; the repo is public, so
`curl https://api.github.com/repos/GuiPadinha/football-analytics-portfolio/actions/runs?per_page=4`)
and the live app itself (`python tools/screenshot.py <url> out.png "<text on the page>"`, then look
at the PNG; it waits for Streamlit to really render, which a plain headless `--screenshot` doesn't).

**Start of session:**
1. Read this file; check [docs/PROGRESS.md](docs/PROGRESS.md) for last session state
2. Give 2-line: where we are + what we're doing today
3. Never modify files outside the repo

**End of session:**
1. Add dated entry to [docs/PROGRESS.md](docs/PROGRESS.md) (move old entries to PROGRESS_ARCHIVE.md when it exceeds 150 lines)
2. Log any new environment/tooling obstacle to [docs/ML_TOOLING.md](docs/ML_TOOLING.md), any new ML/data gotcha to [docs/ML_LEARNING_LOG.md](docs/ML_LEARNING_LOG.md) — as it happens, not just when asked to retrospectively
3. Give 3-line summary: done / unresolved / commit message suggestion

**Enforced, not just requested** (memory alone failed within a session, 2026-07-09):
`.githooks/pre-commit` blocks a commit touching `src/`, `app.py`, `tests/` or `notebooks/` without
`docs/PROGRESS.md`, `ML_TOOLING.md` or `ML_LEARNING_LOG.md` (escape hatch for trivial commits:
`DOC_CHECK_ACK=1 git commit ...`, never `--no-verify`); CI repeats the check as a warning.

---

## Coding Standards

- **Language**: English only — code, comments, docstrings, commits
- **Style**: PEP8, meaningful names, no magic numbers; dataset IDs go in `src/config.py`
- **Functions**: all `src/` functions require docstrings (the "why", not just the "what")
- **No hardcoded paths**: use `config.py` constants or relative paths
- **Notebooks**: must run clean top-to-bottom without errors
- **Data**: never commit — `data/` is gitignored
- **Small decisions**: use best judgement, no confirmation needed for minor choices

---

## Model choice

Guilherme picks the model (Sonnet, Opus, Fable, Haiku) per session; never switch or escalate on
your own. Token efficiency: `/compact` when history is long; point to files, don't paste code.

---

## Learning Mandate

**This project is primarily for Guilherme to learn hands-on ML** — the portfolio is the by-product.
- Narrate the "why" behind every modelling decision, not just the "what"
- Report tradeoffs and negative results honestly (GBM didn't beat logistic — said so)
- Flag real ML/stats gotchas when they come up
- When Guilherme asks "why", explain conceptually before writing more code

→ Concepts log: [docs/ML_LEARNING_LOG.md](docs/ML_LEARNING_LOG.md) | Theory: [docs/ML_THEORY.md](docs/ML_THEORY.md) | Env gotchas: [docs/ML_TOOLING.md](docs/ML_TOOLING.md)
