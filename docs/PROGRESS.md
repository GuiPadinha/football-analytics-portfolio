# Progress Log — Recent Sessions

→ [CLAUDE.md](../CLAUDE.md) | Historical (S1 through 2026-10-03): [PROGRESS_ARCHIVE.md](PROGRESS_ARCHIVE.md)

Add new entries at the top. Move old entries to PROGRESS_ARCHIVE.md when this file exceeds 150 lines.

---

## 2026-12-06 — Phase 5b closed: the negative finishing result, published

Guilherme: "publica o negativo e procede" (the open decision from 2026-11-16).
- **The analysis is now reproducible in the repo.** The 2026-11-16 numbers came from an ad hoc
  script; `src/finishing.py` now has `la_liga_seasons` (17 seasons oldest first, the full
  2015/16 slotted in by the year in its label), `read_la_liga_shots` (open play, penalties out),
  `summarise` (team effect, tau, the top contributor, forward test with and without him) and
  `python -m src.finishing` (~75 s) → `app_data/finishing.json`. Reproduced exactly: 20,908
  shots, Barcelona +255 on 8,148 shots in 17 of 17 seasons, tau 0.026 (0.015-0.030), Messi +81
  (shrunk +59), forward gain 0.00027 (0.00001-0.00052, a 9.0% error cut), without Messi 1.5%
  (-0.00020 to 0.00031). **Not reproduced:** the log's "naive tau 0.051"; this recipe gives
  0.029 (raw xG, 30+ shots). Not published, so left as is.
- **How it works:** new section "Is finishing a skill that lasts?", every figure from the JSON
  (`views/data.load_finishing_summary`); section 2 points to it. README Module A gets the result
  and its two lessons; "What's next" now says finishing beyond one club (Understat).
- Tests: 2 in `test_finishing.py` (season order; `summarise` names the planted star and reruns
  without him), 1 smoke test that the page quotes the file. Docs: ROADMAP (Phase 5 row, 5b ✅),
  PRODUCT_SPEC, ARCHITECTURE, CLAUDE.md. StatsBomb rechecked: still no World Cup 2026.
- **Pushed as `d7da6b1`.** CI: pytest 3.12 and 3.14, app-runtime, warehouse green; dbt-docs
  failed at `deploy-pages` ("Deployment failed, try again later", GitHub's side; the site kept
  serving, 200), so this docs commit retries it. Live: How it works shows the new section with
  the file's figures, Home renders. **The half-updated-deploy fix is proven on Cloud:** the page
  imported a function new in `views/data.py` and rendered with no reboot.
- Keep-alive: 60 days from this push is ~2027-02-04 (Calendar reminder on 2027-02-01).

## 2026-12-06 (later) — `similarity.py` split: `src/per90.py` holds the extraction half

Guilherme: "procede" (next step 4 of the plan).
- **The split:** the 25 names of the extraction half (clock parsing, minutes, positions, action
  counts, the per-90 season tables, SkillCorner physical features, their column constants) moved
  to `src/per90.py` (718 lines); `similarity.py` keeps the 20 of the analysis half (feature sets,
  percentiles, normalisation, K-means, lookalikes, pair closeness, PCA; 504 lines), importing five
  column constants from `per90`. A pure move: no function body changed. Importers rewritten by
  name (13 files), notebook 03's import too; `tests/test_similarity.py` split by what each test
  calls (18 to the new `tests/test_per90.py`, 26 stay).
- **Proof the move changed nothing:** 332 tests pass; `python -m src.pipeline` gives the same
  `metrics.json`, manifest and PNGs (only CRLF on the two JSONs, reverted); `python -m
  src.app_data` gives the same four tables (within 1e-9) and a byte-identical `findings.json`
  (Parquet bytes differed, content not, so the committed file stays); notebook 03 runs clean
  top to bottom (`nbconvert --execute`, output to the temp folder).
- The first `src.app_data` run died reading a Parquet it had just written ("magic bytes not
  found"); the rerun passed. Drive sync, most likely: ML_TOOLING.md.
- Docs: ARCHITECTURE (layers, import table), PRODUCT_SPEC, MODULES, README map, CLAUDE.md, ROADMAP.

## 2026-11-16 (session close) — Phase 5b, steps 6 and the finishing model

Commits this session: 2d4b0cc, b23ee7f, 4d9bf50, ee6bc8f (dbt steps 2-5 + README), 6679b2b (step 6),
6b0f740 (Barcelona landed), 33eef0d (finishing model), bd9956a (forward test). CI green on all.
Details are in the 2026-11-15 entry below (steps 2-6, 5b). **Resume at:** the open decision in
CLAUDE.md next step 3 (publish the negative finishing result vs a caveated per-player value), then
Understat, and the unproven half-updated-deploy fix (check every changed page after the next push
that touches a shared module). Not committed to the app: anything from `src/finishing.py`.

## 2026-11-15 — dbt expansion, step 2: an incremental model

Guilherme: "status, next steps e procede".
- **`int_player_match_actions` is incremental:** append, by match (`match_id not in {{ this }}`),
  `on_schema_change = 'fail'`; the SQL explains `is_incremental()` and the blind spot (a
  re-landed match keeps its old rows: `--full-refresh`).
- **A second dbt target, `file`:** `python -m tools.warehouse --persist [--full-refresh]` keeps
  the tables in `$FAP_CACHE_DIR/warehouse.duckdb`. The default and CI stay in memory, where the
  model is always a full build.
- **Proof:** full build 57 of 57; second run 8.2 s → 3.1 s on that model. Deleted the Premier
  League's 380 matches (10,450 rows) from the persisted table, reran: exactly those came back
  (75,614 rows, 2,616 matches), both parity tests green. Negative control without the filter:
  `unique_together` failed with 75,614 duplicates, 8 downstream nodes skipped.
- **Next:** dbt docs published (step 3), the app as an exposure (4), then README "The dbt layer".
- **Pushed as `2d4b0cc`.** Live app checked: Home and Mahrez's page render.
- **README rewritten** (Guilherme: "melhorias integrais, tralha antiga"): the app comes first
  (what it answers, the pool), then a "How it is built" diagram (Python vs dbt, what the app
  reads), shorter Module A/B, a new "The dbt layer" (it said "pilot, 14 tests, next step: raw
  events"), the run commands in one block, a current repo map. Out: internal jargon ("S1–S8 +
  Phase 2 rigor"), the feature-importance and elbow charts, a claim the player page shows an
  archetype (the redesign removed it). DATA.md: cache ~11 GB, 6,204 pickles (measured).
- **Steps 3–4** (Guilherme: "procede", and step 5 joins the plan): `tools.warehouse --docs DIR`
  builds in memory and runs `dbt docs generate --static` in the same runner (the catalog needs
  the tables), one 2.6 MB HTML. CI job `dbt-docs` (after `warehouse`, pushes only) deploys it to
  https://guipadinha.github.io/football-analytics-portfolio/; Pages enabled in the repo settings (source: GitHub Actions). `exposures.yml`: the app,
  depending on the three `app_data` sources it reads. Limit: CI has no raw layer, so those
  models show SQL and lineage, no column catalog. Live and checked (200, lineage graph renders).
- **Step 5, the app reads the marts:** `src/warehouse_tables.py` reads `player_per90_outfield`
  and `_goalkeepers` from `$FAP_CACHE_DIR/warehouse.duckdb`, drops the key columns and sorts as
  pandas' groupby; `app_data._build_combined_tables(from_warehouse=True)`, with `--from-pandas`
  as the escape hatch; duckdb==2.0.0 in requirements-dev. The goalkeeper mart now names its
  columns in pandas' order (save_pct after minutes). Against pandas, nine leagues: same rows and
  order, rates within 1e-9. Rebuilt `app_data/`: 3,794 players, 2,911 market values, **every
  cluster equal**, `findings.json` byte-identical, largest change 1.4e-14. Build ~68 s (was 3–5
  min). The exposure now depends on the two marts. `tests/test_warehouse_tables.py`: 4 tests.
  Corrected before writing it down: Leverkusen *is* landed; the xG tables stay in pandas because
  the SQL shot-feature parity covers the Premier League only.
- **Step 6, Leverkusen parity (one-off, local):** `int_shot_features` for competition 9 / season 281
  against `build_training_dataset([LEVERKUSEN_2023_24])`: 916 shots both sides, `except all` empty
  both ways, distance/angle differ by at most 2.5e-13. Not a dbt test yet: no committed reference
  for that season and CI has no raw layer.
- **Step 6, xG training shots from SQL:** `warehouse_tables.read_training_shots` + `python -m
  src.pipeline --force --from-warehouse` (`src/pipeline.py`). The match order comes from the cache's
  match lists (Python owns it), then event position. Against `build_training_dataset(TRAIN_SETS)`:
  10,824 shots, same columns/dtypes/order, every column equal except `angle_to_goal` (max 3.5e-13).
  Model trained on each: test ROC-AUC identical (0.7653850018938955), predictions differ by at most
  3.8e-14, out-of-fold xG by 3.5e-14. Needed a cast: a window sum is HUGEINT in DuckDB, float in pandas.
  Default stays pandas (CI has no warehouse). Tests: 2 new in `tests/test_warehouse_tables.py`.
- **Phase 5b, step 1: Barcelona landed.** `config.FINISHING_SETS` (the 16 La Liga seasons) and
  `python -m src.landing --finishing` (entries built like the manifest's, but not written to it:
  no model reads them yet). 486 matches landed from the cache, 11,985 shots (158 to 971 per season).
  dbt 57/57 with them in. The per-90 outfield mart now has 2,228 rows (was 2,170: the extra 58 are
  Barcelona players in non-app seasons; the app reads by competition and season, so it is unchanged).
- **Phase 5b, steps 2-3: the finishing model (`src/finishing.py`, not in the app yet).** Every La
  Liga shot in the warehouse (17 seasons, 20,908 open-play shots; penalties out) scored by the
  production xG model, out of fold where it trained and by the fitted model elsewhere. Empirical
  Bayes: tau (the spread of skill between players, goals per shot) from the method of moments,
  90% interval by bootstrapping players, shrinkage toward the group. Simulation tests recover a
  known tau and find none when there is none. Real data, in three honest passes:
  1. Naive: tau 0.051 per shot. Wrong: Barcelona beat the model's xG in all 17 seasons (+255 goals
     over 8,148 shots, +0.040 per shot), a shift the whole team shares.
  2. Centred on the group's shift: tau 0.019-0.021, but still mixing team and player.
  3. Each shot's baseline raised by its *teammates'* surplus that season (leave-one-out, so Messi
     is not measured against himself; `team_adjusted_xg`): **tau 0.026 per shot, 90% interval
     0.015-0.030**, so players do differ. Messi +81 goals over his teammates' baseline (shrunk
     +59, weight 0.93); Iniesta -19 (-15).
  Split-half (alternating seasons, 26 players with 30+ shots in the first half): the shrunken
  estimate does **not** beat the group shift alone (MSE 0.00176 vs 0.00158; raw 0.00214). So: skill
  spread is there in-sample, and no gain predicting the other seasons, with 26 players. Not
  shown in the app until that is settled.
- **Phase 5b, forward test (`forward_check`, 2026-11-16):** fit on the seasons so far, predict
  the next, for every season in turn (113 player-seasons, 30+ past shots, 10+ next). Squared
  error, shift alone vs shift + shrunken skill (gain = shift minus shrunk, 90% bootstrap):
  all La Liga, team-adjusted **gain 0.00027 (0.00001 to 0.00052)**, a 9% error cut, the interval
  just off zero; raw xG without the team adjustment 0.00018 (-0.00008 to 0.00043); Barcelona only
  0.00028 (0.00001 to 0.00057); **without Messi 0.00005 (-0.00020 to 0.00031)**. Reading: some
  persistent finishing skill, and nearly all the detectable part is one player. No per-player
  ranking in the app on this; the decision is Guilherme's (plan file, "Open decision").

---

---

## Commit Status

Git CLI is used directly (see CLAUDE.md's Session Workflow). This section is only a pointer; check
`git log`/`git status` for the real state. Since 2026-10-01 each phase of the health-check plan is
committed and pushed on its own (Guilherme's request), so `origin/main` tracks the latest
finished phase.
