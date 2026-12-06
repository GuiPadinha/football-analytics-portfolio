# Progress Log — Historical (S1–S8, Phase 0–3)

Sessions from 2026-06-28 through 2026-10-10 (archived 2026-10-03; the 2026-10-02/03, 10-06 and
10-10 entries moved here on 2026-10-17, the 10-10 evening, 10-17 morning, 10-17 afternoon and 10-17 late-afternoon ones on 2026-11-12; 11-12 late afternoon on 2026-11-15; 11-14 night on 2026-12-06).
Committed work only.
→ Recent sessions: [PROGRESS.md](PROGRESS.md)

---

## Original build sessions (S1–S9)

**Historical build log — a different numbering scheme from the Phase 0–9 table below, not a
continuation of it.** S1–S9 tracked the *original* build (2026-06-28 to 2026-06-29, pre-hardening);
the Framework Hardening & Expansion Initiative (Phase 0–9) started right after S8 and reused the
0–9 range for a completely different set of milestones — the same numbers, two unrelated tracks.
S9 (Module C — PUP) was never dropped: it lives on as part of the *new* Phase 9's opportunistic
backlog (see [ROADMAP.md](ROADMAP.md#phases)), which is why it can look "unfinished"
here while the project is already well past Phase 4 below — they're not sequential with each other.

| Session | Focus | Status |
|---|---|---|
| S1 | Scaffold + data exploration | ✅ Done |
| S2 | xG feature engineering | ✅ Done |
| S3 | xG model — baseline | ✅ Done |
| S4 | xG model — upgrade + visuals | ✅ Done |
| S5 | Player similarity — features | ✅ Done |
| S6 | Player similarity — clustering | ✅ Done |
| S7 | Radar charts + visuals | ✅ Done |
| S8 | README + polish | ✅ Done |
| S9 (future) | Module C — PUP | 💡 Scoped only |

---

## 2026-06-28 — Dev environment setup

Fixed `python`/`pip` not recognized: added Python 3.10.7 (`C:\Users\guilh\AppData\Local\Programs\Python\Python310\` + its `Scripts\`) to User PATH; pinned as workspace interpreter in `.vscode/settings.json`. Fixed `CERTIFICATE_VERIFY_FAILED` from Avast intercepting HTTPS — appended Avast root cert to both `certifi` cacert.pem files. `pip install -r requirements.txt` now succeeds (new terminals only — already-open terminals won't pick up PATH change). S1 scaffold partially done (folders, `.gitignore`, `requirements.txt`, `src/data_loader.py` + module stubs) — notebook 01 still pending.

---

## 2026-06-29 — S1 + S2 + S3

**S1:** Notebook 01 ran clean; bonus mplsoccer shot map (all outcomes Goal/Saved/Blocked/Off T/Wayward explicitly coloured).

**S2** (`src/features.py`): distance/angle computed from goalpost geometry (StatsBomb pitch, posts at y=36/44); assist type derived by joining `shot_key_pass_id` to source pass event. Hit real bug: `pass_cross`/`pass_through_ball`/`pass_cut_back` hold `True`/`NaN` — `bool(NaN)` is `True` in Python, so ~72% of assists misclassified as crosses; fixed with explicit `is True` checks.

**S3** (`src/models.py`, `src/visualisation.py`, notebook 02): logistic regression on Leverkusen 2023/24 + PL 2015/16 (10,824 shots, 10.1% conversion), tested on EURO 2024 (1,340 shots) — ROC-AUC 0.786 train / 0.798 test. Cached to `data/shots_*.pkl`. Flagged `assist_type` dummy-variable collinearity for S4. Nothing committed yet.

---

## 2026-06-29 (cont.) — S4

Fixed assist-type collinearity (drop "None" as reference category). Added `train_gradient_boosting()`: tuning sweep; even tuned, GBM (train 0.796/test 0.793) didn't beat logistic (0.786/0.798) — **logistic stays as recommended model**. Added `get_feature_importance()`, `build_player_xg_table()`, `plot_player_xg_ranking()`. Rebuilt cache with `competition_id` column to isolate PL 2015/16 from Leverkusen for the era-benchmark ranking. PL 2015/16 ranking passes sniff test: Agüero/Mahrez/Kane top overperformers, Mitrović/Bony/Jerome top underperformers. Added Learning Goals section to CLAUDE.md. S1–S4 committed.

---

## 2026-06-29 (cont.) — S5

`src/similarity.py`: minutes from StatsBomb `lineups` endpoint (more reliable than reconstructing from Starting XI + Substitution events — `lineups` tracks Tactical Shift position changes directly). Built per-90 event metrics for PL 2015/16 — 300 players at 900-min floor (118 Def / 104 Mid / 78 Fwd; GKs excluded). Hit sparse-column gotcha: `pass_goal_assist` missing from matches with zero assists — fixed with `_safe_bool_column`/`_safe_column` helpers. SkillCorner physical metrics derived from frame-to-frame position deltas; `min_observed_minutes=30` caps extrapolation at 3×. Confirmed zero player overlap between StatsBomb and SkillCorner datasets. Cached `data/player_per90_pl_2015_16.pkl`. S5 committed separately.

---

## 2026-06-29 (cont.) — S6

Added clustering to `similarity.py` and plotting to `visualisation.py`. Key design: **clustering per position group** (not across all outfield players — would just rediscover position). K=4 per group. Results: midfielder cluster Kanté/M'Vila/Gueye/Drinkwater (ball-winning destroyer, anchored by Kanté's title-winning Leicester season); Özil/Fàbregas/Lallana (creative playmaker, Özil's record-assist season); defender cluster Cresswell/Daniels/Bellerín/van Aanholt (overlapping full-backs). One-man defender cluster: Michail Antonio with absurd z-scores (+5.95 goals/90) — documented as labelling limitation, not a clustering bug. Notebook 03 runs clean.

---

## 2026-06-29 (cont.) — S7 + S8

**S7:** `find_similar_players()` — Euclidean distance in standardised space, within position group (continuous ranking, not just cluster membership). `plot_player_radar()` — mplsoccer Radar, axes at 5th-95th percentile. Hit StatsBomb quirk: Kanté stored as `N''Golo Kanté` (doubled apostrophe). Hit mplsoccer gotcha: `Radar.setup_axis` expects plain rectangular `Axes`, not polar (see `docs/ML_TOOLING.md`). Validated: Kanté → Gueye/Tioté/Coquelin/Fernando; Cresswell → Brunt/Davies/Sagna/Bertrand/Daniels; Kane → Vardy/Carroll/Ighalo/Defoe/Agüero. Added Theoretical Concepts Reference and Module C/PUP spec to ML_LEARNING_LOG.md.

**S8:** Replaced placeholder README.md with full project narrative — module framing, honest numbers, embedded PNGs, honest caveats (GBM non-win, Antonio cluster). S6/7/8 committed and pushed ("S6/7 - Radar charts + visuals + final polish + README"). All S1–S8 pushed.

---

## 2026-06-29 (cont. 7) — Phase 0 + Phase 1 complete

Kicked off Framework Hardening initiative. **Phase 0:** `docs/FRAMEWORK.md` charter + `docs/INITIATIVE.md` tracker. **Phase 1:** `src/config.py` (named `Dataset` constants replacing magic id tuples); per-match pickle cache in `data_loader.py`; **correctness fix — penalty-shootout shots (period 5) dropped in `extract_shot_features`** (~75% conversion was inflating EURO test set); null-location guard; `plot_shot_map` ax fix. Pinned `requirements.txt` (+pyarrow, pytest). Added `tests/` with 14 green unit tests (incl. truthy-NaN assist regression test). Notebook 02 rewired to config constants. Committed (`a3ff7cd`).

---

## 2026-06-30 — Parquet cache migration + kernel fix

Migrated notebook-02 shot caches to Parquet (flat tables are parquet-safe; raw per-match cache stays pickle). Rebuilt caches through the fixed pipeline — **penalty-shootout fix confirmed: EURO test 1,340→1,316 shots, test ROC-AUC 0.798→0.765** (honest number on in-game shots only). Updated README to 0.765. Fixed IDE Jupyter kernel (was defaulting to conda base Python 3.9.12): filtered via `.vscode/settings.json` `jupyter.kernels.filter`, normalized all three notebooks' kernelspec to portable `python3`.

---

## 2026-06-30 (cont.) — Phase 2 Module A (xG rigor) complete

Four rigor checks in `src/models.py` + notebook 02, all narrated:
1. **Scaled logistic** — Pipeline/ColumnTransformer; test ROC-AUC essentially unchanged (0.765) — the lesson is clean convergence + comparable coefficients (`distance_to_goal` −0.10 raw → −0.84 per-SD).
2. **5-fold CV** — 0.783 ± 0.009 in-distribution; EURO test (0.765) at bottom edge → real ~1.7-pt league→tournament cost.
3. **Baseline ladder** — no-skill 0.500 → geometry-only 0.712 → full 0.765. ~80% of discrimination is pure shot geometry.
4. **Calibrated GBM** (isotonic) — Brier 0.0661→0.0659, basically nothing; still trails logistic. "Logistic stays" survives a harder test.

New helpers: `build_logistic_pipeline`, `get_coefficients`, `cross_validate_model`, `train_baseline_classifier`, `train_calibrated_gbm`. +5 tests (19 green). Notebook 02 re-run clean. Committed (`bbc4ac8`).

---

## 2026-06-30 (cont.) — Phase 2 Module B (similarity rigor) complete → Phase 2 done

Two additions to `src/similarity.py` + notebook 03 + `visualisation.py`:

**Silhouette score** (`compute_silhouette_scores`, `plot_silhouette_curve`): peaked at K=2 for all three groups but at low absolute values (Defender 0.236 / Mid 0.264 / Fwd 0.262). Low value is the finding — play-styles within a position are a **continuum**, not crisp blobs. K=4 kept deliberately against the metric for archetype granularity, narrated honestly.

**Minutes-weighted position** (`resolve_season_positions`): assigns group by total season minutes, not modal match slot. Reclassified 10 borderline hybrids (Coutinho/Lingard/Mata/Sissoko Forward→Mid, Firmino/Berahino Mid→Forward, Schlupp Mid→Defender, …); counts 118/104/78 → 119/106/75. Did **not** move Michail Antonio — his real minutes are 920 RB/wing-back vs 761 wing, so the fix correctly keeps him a Defender. He's a true positional hybrid; no single-position rule can resolve that.

+3 tests (22 green). Per-90 cache rebuilt. Notebook 03 re-run clean. New `outputs/similarity_silhouette_curves.png`. Committed (`5e5aaef`).

---

## 2026-07-01 — .md restructure

Restructured all .md docs into modular files (none >200 lines). Rewrote CLAUDE.md as lean index (~130 lines). Split ML_LEARNING_LOG.md into: itself (gotchas/decisions log, ~100 lines) + docs/ML_THEORY.md (textbook theory) + docs/ML_TOOLING.md (env gotchas). Created docs/CONTEXT.md (owner/learning goals/career), docs/DATA.md (data sources/cache index), docs/MODULES.md (Module A/B/C specs), docs/ROADMAP.md (session table + Phase 3 scope), docs/PROGRESS.md (this file's parent), docs/PROGRESS_ARCHIVE.md (S1-S8 history). Added .claudeignore (excludes data/, outputs/, __pycache__, binary files). INITIATIVE.md and FRAMEWORK.md kept as-is (already ≤200 lines).

---

## 2026-07-01 — Phase 5 product-layer spec expanded (no build)

Expanded the thin Phase 5 lead (one ASCII sketch in FRAMEWORK.md) into a full interface spec: new `docs/PRODUCT_SPEC.md`. Covers the one-screen design (two lenses — similarity/scouting + xG/valuation), interaction model (sidebar selectors + customizable radar-axis multiselect), a **component→backend reuse map** (every panel powered by an existing tested `src/` function — no new chart code), precomputed-Parquet data flow (`app_data/`, no live StatsBomb pulls), tech decision (**Streamlit** chosen; Dash + static-site rejected with reasons), out-of-scope list, a turnkey build checklist, and ASCII mockups. FRAMEWORK.md product stub now links the spec; INITIATIVE.md + ROADMAP.md Phase 5 marked 🟡 spec-done/build-pending. Docs only — no app code, no model change, 22 tests untouched. Committed (`4be7844`).

---

## 2026-07-02 — Reprioritisation + de-drift (planning only)

"Do it all, structured." Folded the whole code-review backlog into one execution-ordered program and **renumbered the initiative to Phases 0–9**. New **Phase 3 = engineering & reproducibility spine** (CI, `pipeline.py`, `metrics.json` single-source, data manifest) — promoted ahead of data expansion (Phase 4) because the manifest is a prerequisite of the ingestion pipeline and `metrics.json` must exist before we 10× the data/numbers. Old Phase 3 (360 xG) → **Phase 7**; old Phase 5 (Streamlit build) → **Phase 8**; old Phase 6 + Module C → **Phase 9** (opportunistic). Added **Phase 5** (xG uncertainty + hierarchical/empirical-Bayes finishing, header/foot interaction, calibration by stratum) and **Phase 6** (Module B: Mahalanobis distance, possession-adjusted actions, GMM soft membership, richer creative features).

**De-drift in the same pass:** the phase table now lives **only** in INITIATIVE.md (ROADMAP links to it + holds the detailed per-phase task lists); the stale "all uncommitted" note here was corrected against git log (Phases 0–2 + restructure + product spec are committed — `a3ff7cd`/`bbc4ac8`/`5e5aaef`/`4be7844`); CLAUDE.md Current Status + MODULES.md forward-pointers updated. Docs only — no `src/`, notebook, test, or data changes; 22 tests untouched. Committed (`e862a59`).

---

## 2026-07-02 — Phase 3 spine, Checkpoints A+B (CI + data manifest)

First code of the engineering & reproducibility spine.

**Checkpoint A — CI:** `.github/workflows/tests.yml` runs the suite on push/PR to main (Python 3.10 to match the pinned `requirements.txt`, `MPLBACKEND=Agg` so `visualisation.py`'s import-time matplotlib works headless). CI badge added to README (repo slug `GuiPadinha/football-analytics-portfolio`). Also cleared the 3a leftover: renumbered the two `src/config.py` comments that still called the 360 model "Phase 3" → Phase 7. *Push required for the badge to go live / first run to appear.*

**Checkpoint B — data manifest (3e):** new `src/manifest.py` + `tests/test_manifest.py`. `python -m src.manifest` writes `data/manifest.json` (tracked via a new `.gitignore` exception) pinning, per dataset, the sorted match-id set + a short set-hash + local cache coverage, plus content hashes of the two processed `shots_*.parquet` tables. Deliberately timestamp-free → pure function of the data, so only real drift diffs. Generated for real: **3 datasets, 465 matches pinned (380 PL 2015/16 + 51 EURO 2024 + 34 Leverkusen), all cached locally**; `statsbombpy 1.19.0` recorded. Feeds Phase 4's ingestion pipeline.

Tests **22 → 27 green** (+5 manifest tests, all network-free via an injected loader). Committed (`6a1876c`).

**Remaining in Phase 3 (at the time):** 3b (`metrics.json` single-source for key numbers) + 3d (`pipeline.py`/Makefile headless rebuild).

---

## 2026-07-02 — Phase 3 spine, Checkpoint C (3b: metrics.json single source)

Closed the drift vector the whole reprioritisation was about: headline numbers were hand-typed into four docs and had already drifted once (the 0.798→0.765 penalty-fix took four edits to chase).

**New `src/metrics.py`** computes them from the same code/data the models use — xG train/test ROC-AUC + Brier, in-distribution CV mean±std, the no-skill→geometry→full baseline ladder, per-group silhouette peaks, and shot counts — and `python -m src.metrics` writes the committed **`metrics.json`** (repo root, outside gitignored `data/`; deterministic + timestamp-free like the manifest). Split into pure compute (`compute_xg_metrics` / `compute_similarity_metrics` / `build_metrics`, tested on synthetic frames) and an IO wrapper (`write_metrics`) so the unit tests stay offline. **Every emitted value matched the docs on the first run** (0.765 / 0.786 / 0.783±0.009 / 0.5→0.712→0.765 / silhouette 0.236·0.264·0.262 at K=2 / 10,824 · 1,316) — the docs were honest, they just weren't *enforced*.

**Doc-lint** (`tests/test_metrics.py::test_current_state_docs_match_metrics_json`): fails the build if a *current-state* doc (README/CLAUDE/MODULES/DATA) prints a number that differs from `metrics.json`. Append-only history (PROGRESS, INITIATIVE log entries, ML_LEARNING_LOG, the archive) is deliberately exempt — an old dated entry may keep the 0.798 it reported then. Deferred the test-count number (a repo fact, not a model output). Docs now *reference* the file: README callout under the results table, CLAUDE.md key-numbers note, ROADMAP 3b marked done.

Tests **27 → 31 green** (+3 pure-compute, +1 doc-lint). Committed (`102a134`).

**Remaining in Phase 3 (at the time):** 3d (`pipeline.py`/Makefile headless rebuild).

---

## 2026-07-03 — Phase 3 spine, Checkpoint D (3d: pipeline.py + Makefile) → Phase 3 complete

Closed the last Phase 3 checkpoint. New **`src/pipeline.py`** chains the already-tested `src/` functions into a headless, non-notebook rebuild — mirrors notebooks 02/03 exactly rather than reimplementing them: build/reload the xG shot tables and the per-90 similarity table (skip the raw StatsBomb pull when the `data/` cache already exists, same `REBUILD` logic the notebooks use), train the logistic + GBM models and write all 4 Module A output PNGs, cluster each position group (K=4, matching the Phase 2 silhouette call) and write all 4 Module B output PNGs, then call `write_manifest()`/`write_metrics()` last (order matters — metrics.json reads the tables the earlier steps just built). Runnable as `python -m src.pipeline`, with `--force` (bypass caches, re-pull raw data) and `--skip-plots` (data + manifest/metrics only) flags.

A thin root **`Makefile`** wraps it (`make pipeline`, `make pipeline-force`, `make test`) for anyone with `make` on their PATH — confirmed it isn't on this Windows machine (checked both PowerShell and Git Bash), so `python -m src.pipeline` stays the primary, always-works entry point; the Makefile is a convenience for CI/WSL/Linux contributors, not a requirement.

**Verified for real, not just unit-tested:** ran `python -m src.pipeline` end-to-end against the existing local `data/` cache (no `--force`, so no fresh network pull) — reproduced `metrics.json` and `data/manifest.json` **byte-for-byte** (`git status` showed no diff on either), which is the concrete proof the pipeline is a faithful non-interactive twin of the notebooks rather than a rewrite that happens to look similar. All 8 output PNGs regenerated cleanly.

+5 unit tests (`tests/test_pipeline.py`) — the one piece of genuinely new logic (rebuild-vs-reuse cache decisions in `build_shot_tables`/`build_similarity_table`), tested network-free via monkeypatched builders, same pattern as `test_manifest.py`. Tests **31 → 36 green**. Committed as part of `ce45e74` (bundled with `ARCHITECTURE.md` + docs cleanup in that session's single commit).

**Phase 3 (engineering & reproducibility spine) is now fully done. Next: Phase 4 (multi-competition ingestion + data expansion).**

---

## 2026-07-04 — docs pass: git policy, ARCHITECTURE.md, SofaScore/FlashScore note

Guilherme is showing the repo to a friend and flagged two things: wanted the git-CLI-forbidden rule
relaxed (he'd only used GitHub Desktop because he thought I couldn't run git; I can), and wanted
more infra-level documentation of how `src/` actually fits together.

**Git policy relaxed:** CLAUDE.md's Session Workflow no longer says GitHub-Desktop-only; `git
status`/`log`/`diff`/`add`/`commit` are fine to run directly (still: only commit when asked, no
force-push, prefer new commits over amends — the normal global caution, not a project-specific one).

**New `docs/ARCHITECTURE.md`:** the module dependency graph CLAUDE.md's one-line-per-file layout
never had. Built from the actual `grep "from src"` import graph, not guessed — two things stood
out enough to call out explicitly: `models.py`/`visualisation.py` import nothing from `src/`
(dataset-agnostic, work for whatever DataFrame a caller hands them), and `features.py`/
`similarity.py` don't import `config.py` either (they take ids/`Dataset` objects as parameters —
only `manifest.py`/`metrics.py`/`pipeline.py` pin down *which* competitions via `config.py`
defaults). Also documents the DataFrame-schema contracts an import graph can't show (e.g.
`models.build_feature_matrix` hard-assumes column names `features.py` produces, with no shared
type checking it) and the pure-compute/IO-wrapper split `manifest.py`/`metrics.py` both use (why
the test suite stays offline). Cross-linked from CLAUDE.md's docs list; closes the Phase 9
backlog item flagged earlier the same day.

**DATA.md gap closed** (found while verifying doc consistency at Guilherme's request): the two
committed provenance/metrics files (`metrics.json`, `data/manifest.json`) were never documented
there — added a short table. Also added a **candidate alternative data source** note: SofaScore/
FlashScore match-info as a fallback if Phase 4's StatsBomb availability friction bites — with the
honest caveat that it's match-level/box-score data (no per-shot x/y), so it can't replace StatsBomb
for Module A, but could supply the external match-importance/standings labels Module C (PUP) has
been blocked on since it was scoped. Cross-linked from ROADMAP Phase 4d and MODULES.md's PUP spec.

Docs only — no `src/`, notebook, test, or data changes; 36 tests untouched. Committed as part of
`ce45e74`.

---

## 2026-07-04 (cont.) — doc-style cleanup: concept headers over narrative, paragraphs over crammed bullets

Guilherme flagged a recurring style issue across the docs: section headers written as narrative/
rhetorical framing ("Why this exists", "Who it's for") instead of direct concept labels, and bullet
points in PRODUCT_SPEC.md/ARCHITECTURE.md that were really 2+ sentences of connected reasoning
squeezed into one bullet rather than written as prose. Confirmed scope and direction with him first
(3 quick questions) rather than guessing across ~10 files: fix applies to all conceptual docs except
README (deliberately pitch-styled per CONTEXT.md's portfolio-framing policy); dated log entries in
PROGRESS/PROGRESS_ARCHIVE/ML_LEARNING_LOG get a soft touch only, keeping their day-to-day detail;
headers should stay short *phrases*, not compressed to single words that lose the "how/why" framing
(e.g. "How the Modules Combine", not "Module Interaction").

**FRAMEWORK.md** and **PRODUCT_SPEC.md** got the heaviest rewrite: renamed headers ("Why this
exists" → "Purpose", "Who it's for" → "Audience", "The one screen" → "Screen Layout", "Explicitly
NOT in scope (so we stop wondering)" → "Out of Scope", etc.) and trimmed conversational asides in
the intro prose ("This is the part where the user inputs something..." → a direct statement of what
the input is). Structured spec-sheet bullets (Input/What happens/Output/Decision-it-informs) were
left as bullets — that's parallel-field structure, not the narrative-bullet problem.

**ARCHITECTURE.md**: converted the "Implicit contracts" bullet pair (each one really 2-3 sentences
of connected reasoning about one schema dependency) into two prose paragraphs, per the fix
previewed and approved before the rewrite. Renamed a few headers to drop rhetorical parentheticals
("Import graph (who actually imports whom)" → "Import Graph") and standardised header capitalisation
across the file.

**CONTEXT.md, MODULES.md, DATA.md, ROADMAP.md, CLAUDE.md**: reviewed, no changes needed — already
concept-first with appropriately short/parallel bullets, not the flagged pattern.

**INITIATIVE.md**: two inline bold lead-ins echoed the same narrative-question pattern at
paragraph level ("**Why this initiative exists:**", "**Why the spine goes first (over the earlier
...)**") — reworded to "**Origin:**" and "**Sequencing rationale:**". Its dated "Log" section is
left alone, same reasoning as PROGRESS.md.

**PROGRESS.md / PROGRESS_ARCHIVE.md / ML_LEARNING_LOG.md**: reviewed under the "soft touch, keep
day-to-day detail" instruction — headers are already dated/factual (not the rhetorical-question
pattern) and bullets are one-gotcha-per-item, not multi-idea crams, so left unchanged rather than
edited for the sake of it.

Verified no stale cross-references after the header renames (grepped for every renamed heading's
old text and the one line-number anchor link that pointed into FRAMEWORK.md); full suite re-run,
36/36 still green, doc-lint untouched since none of the changed prose overlaps a `metrics.json`-
checked number. Docs only. Committed as part of `ce45e74`.

---

## 2026-07-04 (cont.) — quick experiment: does more league volume help xG generalisation? + obstacle-doc gaps closed

Guilherme asked three things before signing off: what obstacles this session hit and whether they're
documented, whether there's any evidence yet that the Phase 4 data actually helps the model, and
whether the non-shooting event data (passing, positioning, tackling) is being used anywhere.

**Obstacle docs:** most of the session's real obstacles were already logged (sparse-column crash →
ML_LEARNING_LOG.md/ARCHITECTURE.md; La Liga-is-mostly-Barcelona → DATA.md). Three weren't: Git Bash's
lack of network egress (PowerShell has it), a background pull's stdout-redirect hiding output from the
harness's own tracker, and the Serie A 2015/16 `IncompleteRead` transient pull failure. All three added
to ML_TOOLING.md, plus a "How to use this file" footer and a CLAUDE.md end-of-session checklist line
so this gets logged as it happens, not retrospectively.

**Non-shooting data:** Module B already uses it (`ACTION_COLUMNS` in `similarity.py` — key passes,
progressive passes, dribbles, pressures, interceptions, tackles — per-90 for player similarity).
xA/chance-creation (passing) and 360-context xG (positioning) are already scoped, unstarted backlog
items (Phase 9 / Phase 7). Flagged one new idea not yet on the roadmap: a possession-value
(VAEP/xT-style) model that scores every event, not just shots/completed passes — the real answer to
"value a tackle," a bigger lift than xA, Phase 9+ candidate.

**Quick retraining experiment** (scratch script, not committed — `phase4_train_expansion_experiment.py`):
same logistic pipeline, same untouched EURO 2024 test set, three training sets built from already-cached
Phase 4 data. Result:

| Training set | Shots | Test ROC-AUC | Test Brier |
|---|---|---|---|
| Baseline (Leverkusen+PL 2015/16) | 10,824 | 0.7654 | 0.0651 |
| + La Liga/Serie A/Ligue 1 2015/16 | 38,804 | 0.7662 | 0.0656 |
| + all 16 Barcelona seasons too | 50,789 | 0.7678 | 0.0659 |

Test ROC-AUC creeps up ~0.1–0.2 points per data addition — smaller than the ±0.009 fold-to-fold noise
the Phase 2 CV already measured, so not distinguishable from noise. Test Brier gets marginally *worse*
each time even as train ROC-AUC rises more (0.786→0.804→0.803): the added shots fit the training
distribution better without transferring to the out-of-distribution tournament test. Reads as
confirmation, not contradiction, of the earlier CV finding — the league→tournament shift is
structural, not a sample-size problem, so raw volume alone won't close it. Caveat: naive pooling, no
cross-league normalisation — Phase 4b's real version needs that before this is a final verdict; this
was a smoke test to answer "does it help at all," not the production wiring decision.

Docs only (`ML_TOOLING.md`, `CLAUDE.md` end-of-session checklist) + this log entry — the experiment
script itself is scratch, not part of the repo. 41 tests untouched. Also added to
[ML_LEARNING_LOG.md](ML_LEARNING_LOG.md)'s Module A gotcha list. Committed as part of `0d4d2fe`.

---

## 2026-07-04 (cont.) — +10 tests (model input/output/functioning validation) + Module A→B→C ordering pass

Guilherme asked for tests validating the models more directly (input/output/functioning/features,
beyond the existing unit tests), and to standardise on telling the module story as A→B→C everywhere
(narration and docs), reserving a lead-with-B exception for contexts where it genuinely reads better
(e.g. the recruitment walkthrough in FRAMEWORK.md, left as B→A since that's the real workflow order).

**New `tests/test_contracts.py`** (3 tests): pins the schema contracts `ARCHITECTURE.md` describes
but nothing previously enforced — `extract_shot_features`'s output covers every column
`build_feature_matrix` needs, `ASSIST_TYPES` covers every category `_classify_assist` can produce,
and `PER90_FEATURE_COLUMNS` stays a pure function of `ACTION_COLUMNS` rather than a second
hand-maintained list.

**Domain sanity checks** (`test_models.py`, +3): a closer shot must get higher predicted xG than a
farther one, a penalty must get higher predicted xG than an otherwise-identical open-play shot, and
`build_player_xg_table` aggregates shots/goals/xg_diff correctly — invariants a metric like ROC-AUC
can't directly guarantee (a model can rank well on average while getting an individual comparison
backwards).

**Coverage gaps closed:** `game_state_score_diff` reflects the score *before* a shot's own goal is
credited, not after (`test_features.py`, +1) — a subtlety the docstring already explained but nothing
tested; `find_similar_players` excludes the queried player, restricts to their position group, respects
`n`, and raises on an unknown player (`test_similarity.py`, +3) — previously zero coverage on the
function that actually powers the "players like X" lookup.

Tests **41 → 51 green**. CLAUDE.md's two test-count mentions updated to match (not doc-lint-enforced —
a repo fact, not a model output — but kept accurate manually).

**Ordering pass:** swapped `docs/FRAMEWORK.md`'s Target User table + Module B/A section order (was
B-then-A) to A-then-B; swapped `ML_LEARNING_LOG.md`'s section order (was A, C, B) to A, B, C;
reordered one Phase 4 table cell and one Phase 4 prose sentence in `INITIATIVE.md`/`ROADMAP.md` that
listed Module B before Module A. Left the FRAMEWORK.md recruitment walkthrough's B-then-A story order
alone — finding similar players before checking their xG is the actual workflow sequence, not a
labelling inconsistency.

Docs + tests only — no `src/` changes; suite re-run clean after every edit. Committed as part of
`1c8d90d`.

---

## 2026-07-04 (cont.) — +8 more tests (determinism, zero-shot edge case, real-data sanity checks) + a real bug fix

Followed up on the parked test ideas from the previous entry.

**New `tests/test_data_sanity.py`** (6 tests, parametrized over `shots_train.parquet`/
`shots_test.parquet`): the one deliberate exception to "network-free, synthetic data only" — reads
the real cached shot tables and checks geometry stays within pitch bounds, no missing values in any
model-input feature column, and goal rate stays in a wide plausible band. Skips cleanly (not fails)
wherever `data/` isn't present, e.g. CI or a fresh clone.

**Determinism test** (`test_models.py`, +1): fitting the logistic pipeline twice on identical data
must give identical coefficients — guards against a future stochastic-solver swap silently breaking
reproducibility.

**Zero-shot-match edge case** (`test_features.py`, +1) **found a real bug**: `extract_shot_features`
crashed on a synthetic match with zero Shot events, because `shot_body_part`/`shot_type`/
`shot_outcome`/`shot_key_pass_id` were still bare column accesses — the same sparse-column crash
shape as the Barcelona 2020/21 fix, one level sparser (missing because the match has no shots at
all, not just a missing flag on an existing shot). Fixed by routing all four through the existing
`safe_column` helper. Not yet hit by real data (StatsBomb matches essentially always have ≥1 shot),
but worth fixing now that ~2,400 Phase 4 matches make it not-quite-negligible, and the edge-case test
found it before production data did.

Tests **51 → 59 green**; CLAUDE.md's two test-count mentions updated. Logged in
[ML_LEARNING_LOG.md](ML_LEARNING_LOG.md). `src/features.py` changed (the fix); everything else
docs/tests only. Committed as part of `1c8d90d`.

---

## 2026-07-04 (cont.) — Phase 8 minimal build: app.py + app_data.py, jumped ahead of strict phase order

Agreed plan going into this: prioritise a minimal Streamlit build for the ~2026-07-11 friend demo
over finishing Phase 4b/4c first, since the demo needs "something clickable" and the earlier
smoke-test showed more league volume wasn't the highest-value next step anyway.

**New `src/app_data.py`** (`python -m src.app_data`): the offline build step — writes three small
Parquet artifacts to `app_data/` (committed, ~520KB total, no Git LFS needed): `player_per90.parquet`
(per-90 features + a K=4 style-archetype `cluster` label per position group), `player_xg_table.parquet`
(`build_player_xg_table` output), `shots_with_xg.parquet` (shots + predicted xG for the shot map).
Scoped to Premier League 2015/16 (`config.SIMILARITY_SET`) — the one dataset with a full similarity
*and* xG pool already computed; the spec's multi-competition sidebar pickers are a later pass, not v1.

**New `app.py`**: sidebar (position group → player → radar-axis multiselect) drives a radar chart,
a "players like X" ranking (`find_similar_players`), a finishing over/under panel (goals/xG/diff +
shot map), and an "under the hood" expander — reads `metrics.json` directly for headline numbers
plus a live (`st.cache_data`-cached) per-group silhouette curve, skipping a fourth precomputed
artifact just for the methodology plots. `.streamlit/config.toml` themes it (accent colour matches
the radar chart's own blue). `streamlit==1.58.0` pinned in `requirements.txt`.

**Verification, and its limits:** no browser tool available in this session, so verified headless via
Streamlit's own `AppTest` harness (`streamlit.testing.v1`) instead of skipping verification — ran the
full script for all 3 position groups, 8 different players (including one with zero logged shots, to
exercise the "no shot data" info branch, and one with an accented name, "Aleksandar Mitrović"), and the
zero-radar-axes edge case; zero exceptions across every combination. **This confirms script-level
correctness, not visual correctness** — the actual rendering hasn't been eyeballed in a browser yet;
say so plainly rather than claim more than was checked. `streamlit run app.py` locally is the
remaining step before trusting the visual layout.

Tests unaffected (59 green, unrelated to app.py/app_data.py). Docs updated: PRODUCT_SPEC.md's Build
Checklist (mostly checked off — deploy is the one step left, needs Guilherme's own Streamlit Cloud
account), ROADMAP.md/INITIATIVE.md's Phase 8 status, CLAUDE.md's Current Status + Repository Layout.
Archived the two oldest same-day entries below (docs pass, doc-style cleanup — already committed via
`ce45e74`) into PROGRESS_ARCHIVE.md, since this file was well past the 150-line threshold.

**Next: deploy to Streamlit Community Cloud (Guilherme's step), then decide Phase 4b/4c scope.**
Committed as part of `7f7a4e4`.

---

## 2026-07-05 — first real use of the app: two bugs found (not model bugs), then a UX pass

**Two real bugs, found by Guilherme actually running the app** (both environment/tooling, not a
model or logic bug): (1) Streamlit's first-run "Welcome" email prompt blocks the terminal silently
on a machine's very first `streamlit run` — pre-answered via `~/.streamlit/credentials.toml`.
(2) My own `.streamlit/config.toml` had `headless = true`, meant for deployment, which silently
stopped `streamlit run app.py` from auto-opening a browser locally. Removed it. A third non-bug:
Guilherme was launching `app.py` via VS Code's Run button, which invokes plain `python`, not
`streamlit run` — bare mode, no server, no browser, just harmless warnings. All three logged in
[ML_TOOLING.md](ML_TOOLING.md).

**UX pass on first feedback** (search, more stats, "expect more to come"): replaced the two-step
sidebar position→player flow with one global, prominent search box (Streamlit's own selectbox
already filters live while typing — no new dependency); added per-position "signature stats" (3
role-relevant per-90 metrics with percentile rank — defender/midfielder/forward each get a
different trio) and a full 9-stat table with percentiles in an expander. Found and fixed a real
Streamlit gotcha along the way: a selectbox whose `options` list changes (the search box, narrowed
by the position filter) needs an explicit `key` tied to what changes it, or Streamlit tries to carry
a now-invalid selection forward and raises a raw `KeyError` from its own session-state internals —
keyed it on the filter value so the widget resets cleanly instead. Verified headless via `AppTest`
across every position filter × several players again after each fix.

Named, not silently skipped: true SofaScore-depth stats (completion %, duels won %) need new
features from raw events (a denominator, not just a different chart) — flagged in the app itself
and in PRODUCT_SPEC.md, not faked with today's counts-only data.

Docs: PRODUCT_SPEC.md "Post-v1 additions" section, ML_TOOLING.md (+2 gotchas). Tests unaffected
(59 green — none cover `app.py` itself, per Phase 8's presentation-shell scope). Committed as part
of `7f7a4e4`.

---

## 2026-07-05 (cont.) — goalkeeper feature engineering + a World Cup 2026 backlog note

Two asks that arrived mid-session: add goalkeepers to Module B, and note a 2026 World Cup
predictive-model idea for later.

**Goalkeepers:** investigated StatsBomb's `Goal Keeper` event schema on real cached data before
writing anything (`goalkeeper_type` values across 15 matches: Shot Faced, Shot Saved [+3 rarer
synonyms], Goal Conceded, Collected, Punch, Keeper Sweeper). New `extract_goalkeeper_match_actions`
+ `build_goalkeeper_per90_features` (`src/similarity.py`) give keepers their own feature set —
shots faced, saves, goals conceded, claims, punches, sweeper actions per 90, plus `save_pct` — kept
deliberately separate from the outfield `ACTION_COLUMNS` rather than a branch inside the same
function (a keeper's tackle/pass-progression rate is meaningless; same "cluster per position
group" lesson as S6, one step further). Refactored the shared match-iteration loop out of
`build_player_per90_features` into `_build_season_minutes_and_actions` so both builders reuse it —
verified byte-identical output for the existing outfield function before trusting the refactor.
+2 tests (`test_similarity.py`). Verified on real PL 2015/16 data: 27 keepers clear the 900-minute
floor, recognisable names (Čech, de Gea, Lloris, Courtois, Schmeichel). One honest caveat found by
actually looking at the numbers: `save_pct` (25-51%) reads lower than the broadcast "save %" stat
(usually 65-75%) — likely because StatsBomb's `Shot Faced` count isn't restricted to shots on
target. Documented in MODULES.md rather than hidden or asserted-correct without checking.

**Not done in this pass, on purpose:** wiring goalkeepers into `config.py`, clustering (own K?),
or the app's position filter — a separate integration decision, not rushed into the same pass as
the feature engineering.

**World Cup 2026 note:** added to ROADMAP.md/INITIATIVE.md's Phase 9 backlog — flagged that the
first step has to be checking whether StatsBomb has released *any* open data for it yet, since
every tournament this project already uses was released after the tournament ended, not live, and
the 2026 World Cup may still be running. Scope (target, features, train set) deliberately left
undefined until that's checked.

Tests **59 → 61 green**. `src/similarity.py` + `tests/test_similarity.py` changed; docs updated
(MODULES.md, ML_LEARNING_LOG.md, ROADMAP.md, INITIATIVE.md, CLAUDE.md test count). Committed as
part of `29f753f`.

---

## 2026-07-05 (cont.) — round 2 first-use feedback: real search, dark theme, defender stats, and Phase 4b actually wired in

Four asks in one message: the round-1 search still didn't read as "typing search," why the app is
locked to one 2015/16 league, a dark teal/gray + orange/blue theme, and assists/clearances still
not visible for a player.

**Real typing search:** swapped the round-1 `st.selectbox` for an `st.text_input` that narrows a
match list once committed, feeding a selectbox of current matches with the top one pre-selected —
the text box is now the obvious first thing to type into, not a dropdown you click open before
typing. (Correction added 2026-07-06: this does not rerun on every keystroke the way this entry
originally said — `st.text_input` needs Enter or a blur to commit; caught by actually driving the
app with Playwright, see ML_TOOLING.md.)

**Phase 4b actually wired in:** the app's player pool now spans `config.SIMILARITY_SETS` — PL/La
Liga/Serie A/Ligue 1 2015/16 + Frauen Bundesliga/FA WSL 2023/24 — **1,511 players** (up from 300),
clustered together per position group in `src/app_data.py`. Verified: typing "Kan" now surfaces
Kanté, Kane, Kankava, Kana-Biyik, Zukanović, Rytting-Kaneryd and Mbokani across 4 different
competitions in one search. Named the real ceiling explicitly rather than just widening quietly:
StatsBomb's free data has no recent men's top-flight season at all (2015/16 is the cap for all
four men's leagues here), so this is "wider," not "newer," for the men's side — the women's
leagues (2023/24) are the newest full-season data anywhere in this project. **No cross-league
normalisation yet** — flagged in the app's "players like X" panel and "Under the hood" expander as
a coarser signal than a same-league match, matching Phase 4b's original open item rather than
quietly resolving it.

**Dark theme:** `.streamlit/config.toml` repainted (`base="dark"`, orange primary, teal/gray
backgrounds); `app.py` mirrors the palette in matplotlib rcParams (figure/axes backgrounds, text,
grid, a custom orange/blue property cycle) so charts match the surrounding chrome. `plot_player_radar`
gained optional dark-friendly colour params (default unchanged — notebooks/pipeline PNGs unaffected).
**Not visually verified in a browser** — no screenshot tool available this session; verified via
Streamlit's headless `AppTest` harness only (script-level correctness). Asked Guilherme to eyeball
`streamlit run app.py` before calling the look done.

**Assists + defender stats:** `assists_p90` promoted into Midfielder/Forward signature stats (it
was already computed, just buried in the stat expander); new `clearances`/`blocks` action columns
(`ACTION_COLUMNS` 9→11) for Defender's signature stats. Checked StatsBomb's real `Clearance`/`Block`
event schema on cached data first — no goal-line-specific sub-type exists, so a plain clearance
count is the honest available proxy, stated as such in the app and MODULES.md.

**A real bug found along the way, not by production data:** the new clearances/blocks test exposed
that `extract_player_match_actions`'s zero-completed-passes fallback built a shapeless empty Series
(plain `RangeIndex` instead of the `(player, team)` `MultiIndex` every other action Series carries
even when empty) — corrupted `pd.concat`'s output shape whenever it was the only all-empty column.
Fixed by deriving the empty case the same way as everywhere else in the function. Unreachable with
real StatsBomb matches (always have passes), but a real landmine. See ML_LEARNING_LOG.md.

**Housekeeping:** regenerated `metrics.json` (silhouette shifted slightly for the new feature count,
e.g. defender 0.236→0.223 — same "soft continuum" finding, doc-lint test still green) and the
pipeline's cached per-90 pickle, so neither silently serves stale 9-column data. **Not done:**
re-executing notebook 03 — its saved cluster/neighbour tables were computed on 9 features and are
now a snapshot of the last real run, not current code; deferred rather than rushed, since the
clustering outcome could shift enough (which players land in which cluster) to need a careful
narrative re-check, not just a mechanical re-run.

Tests **61 → 65 green**. Full pytest suite + a headless `AppTest` smoke script covering typing
search, competition filter, and all 3 position groups, all green.

**Also raised, not yet addressed:** wanting all La Liga data available (not just the one full
season — the 16 Barcelona-only seasons are pulled but not wired in) and a new "player career" page
with multi-season drill-down + international-tournament stats + trophies/individual awards/MOTMs.
The last part doesn't exist in any current data source (StatsBomb has no honours/awards data at
all) — scoping this with Guilherme rather than guessing at it. Committed as part of `428496f`.

---

## 2026-07-06 — real screenshots surfaced a real bug: radar chart stayed white; whole-number totals added

Guilherme finally saw the round-2 theme pass running (screenshots) and the dark theme was broken
in one specific place — the radar chart — plus two functional asks: raw counting stats (not
per-90 decimals) as the headline numbers, and more visually engaging charts.

**Real bug, root-caused not patched around:** mplsoccer's `Radar.setup_axis()` defaults
`facecolor='#FFFFFF'` and calls `ax.set_facecolor()` itself *after* the axes already had the
correct dark background from rcParams — silently overwriting it. Every other chart (silhouette
curve, etc.) was already fine, which is what made this one white chart suspicious rather than "the
whole theme is broken." Fixed by threading `circle_facecolor` through to `setup_axis()` too.
Verified by actually rendering a synthetic radar and reading the saved PNG's pixel RGB values
(`#12181a` at the axes region) rather than re-reading the code and assuming.

**Whole-number totals:** `build_player_per90_features` now keeps raw `ACTION_COLUMNS` season
totals alongside the `_p90` rates (both in the same table — no separate rebuild path). Signature
stat cards now lead with the season total (e.g. "29" goals) with the per-90 rate + percentile
moved into the hover tooltip. Sanity-checked against reality: Cristiano Ronaldo's 2015/16 La Liga
non-penalty-goal total came out to 29 (real total was 35 incl. penalties) — checks out.

**A second real bug found while touching this table:** the "All per-90 stats" table sorted on a
pre-formatted percentile *string* ("98th"/"9th"), which sorts lexically wrong for single- vs
double-digit values. Fixed by sorting on the numeric percentile before formatting for display.

**More visual interest, per the dataviz skill:** invoked it before touching any chart/stat-tile
code. "Players like X" was a plain dataframe — converted to a horizontal bar chart
(`plot_similar_players_bar`, new in `visualisation.py`): one hue (the app's orange accent) with an
opacity ramp for closeness, direct distance labels at each bar's tip, recessive gridlines — the
skill's "compare magnitude → bar, sequential" form, not a categorical palette, since each row is
one entity's distance, not several parallel series. Kept the old dataframe as a "Table view"
expander underneath (the skill's "every chart needs a table-view twin" rule).

Tests **65 green, unchanged** (no new src logic needing a test — `plot_similar_players_bar`
follows the existing convention of not unit-testing plotting functions; `build_player_per90_features`'s
new raw columns are exercised by the full suite passing unchanged). `app_data/player_per90.parquet`
rebuilt (1,511 players, unchanged counts — just wider columns) and re-verified via the `AppTest`
headless smoke script.

**Answered, not yet actioned:** whether 2015/16 across the four men's leagues is "for
normalisation" — no, it's StatsBomb's actual data ceiling (that's the *only* full season available
for each), not a deliberate choice; and yes, real data is still on the table — the 16 Barcelona-only
La Liga seasons (2004/05–2020/21) are pulled (events) but not wired in (no lineups yet), which is
the direct lever for multi-season "career" depth already under discussion.

---

## 2026-07-06 (cont.) — got real browser eyes on the app; new feedback logged as backlog, not built

Guilherme asked whether "Chrome headless + screenshots" (a technique a friend uses) makes sense
for Claude Code, since he suspected it might be terminal-only by design.

**It works, and it's now a documented capability.** Not a hard limitation — terminal access plus
an image-capable file-read tool is enough once something puts a real screenshot on disk. Getting
there took two wrong turns, both logged in [ML_TOOLING.md](ML_TOOLING.md): plain
`msedge --headless --screenshot` only ever captured Streamlit's loading skeleton (it waits for
the page `load` event, but Streamlit's content arrives after that, over a WebSocket); Playwright
fixed the waiting problem but its own browser download failed on this machine (Avast HTTPS
interception, the same class of issue as the earlier `certifi` gotcha) — worked around by pointing
Playwright at the already-installed Edge (`channel="msedge"`) instead of downloading one.

**Used it to actually verify the previous round's fixes** — confirmed via real screenshots (not
just re-reading the diff) that the radar chart's dark background genuinely renders now, signature
stats show whole numbers, and the "players like X" bar chart's colour ramp is correct (checked
actual pixel RGB values: closest match = full accent orange, fading toward the background for
farther matches).

**Found one real inaccuracy while poking at it further:** the app's search box does not rerun on
every keystroke the way earlier session comments/docs claimed — `st.text_input` needs Enter or a
blur to commit (it shows its own "Press Enter to apply" hint). Corrected the claim in `app.py`,
`docs/PRODUCT_SPEC.md`, and the placeholder text; left already-dated PROGRESS_ARCHIVE.md entries
alone (append-only history records what was believed at the time, same policy as the old 0.798
xG figure). The underlying UX (type a name, hit Enter, get filtered results) is unaffected — only
the "how it works" description was wrong, not the behaviour itself.

**New feedback captured as backlog, deliberately not built tonight** (Guilherme's own call —
"save all that for next session"): a sortable all-players leaderboard with goals *including*
penalties (so outliers like Sergio Ramos's penalty count show up) and visible xG where available;
the "Under the hood" methodology expander flagged as low-value/under review pending more charts;
goalkeepers still not wired into the app (feature engineering has existed since 2026-07-05); and
clickable "similar player" names for recursive drill-down (his message was cut off after "but" —
there was an unstated caveat, needs confirming before building). Full detail in
[PRODUCT_SPEC.md](PRODUCT_SPEC.md)'s new "Backlog from 2026-07-06 feedback" section.

Tests **65 green, unchanged** — only doc/comment accuracy fixes this pass, no behaviour change.

---

## 2026-07-06 (cont. 2) — shipped the player leaderboard (backlog item #1) + goals-incl-penalties column

Picked up the 2026-07-06 backlog. Of the five deferred items, the **all-players leaderboard** was
the only one with no blocker — goalkeepers still need a clustering/K design call, and the clickable
drill-down is blocked on an unfinished "but..." caveat from the last feedback message. Built it end
to end.

**New display-only `goals` column (incl. penalties).** The whole point of the leaderboard (per
Guilherme: spot penalty-inflated tallies like a centre-back topping the goals list) needs a goal
total *with* penalties — which didn't exist. `ACTION_COLUMNS`' `non_penalty_goals` strips them on
purpose (penalties convert ~100%, so counting them in the similarity features would just reward
penalty-takers as scoring skill). Added `goals` to `extract_player_match_actions` and a new
`DISPLAY_COUNT_COLUMNS = ["goals"]` constant threaded through `build_player_per90_features` —
kept deliberately *out* of `ACTION_COLUMNS`/`PER90_FEATURE_COLUMNS`, so it never enters
clustering / PCA / radar / percentiles, only the human-readable table. No `_p90` rate for it (a
"penalty-goals per 90" stat nobody asked for). New unit test locks the split in
(`goals` counts a penalty, `non_penalty_goals` doesn't).

**Leaderboard view in `app.py`.** A sidebar `View` radio toggles Player explorer ↔ Leaderboard;
the leaderboard branch renders after the shared position/competition filters and `st.stop()`s
before any player-only widget, so it's a minimal-diff addition, not a re-indent of the existing
page. `render_leaderboard` shows one sortable `st.dataframe` (Player/Team/Competition/Position/
Minutes/Goals/Non-pen goals/Assists) left-joined to the flagship xG table for `xG`/`G-xG` —
**blank, not faked**, for the ~2/3 of the pool outside Module A's training set, same honesty as
the single-player finishing panel. `st.column_config.NumberColumn` keeps columns numeric (so
header-click sort is real) while formatting ints/`%+.1f`. Default sort Goals desc.

**Verified headless** (rebuilt `app_data`, then AppTest drove the Leaderboard view: 1511 rows, no
exception, sorted Goals-desc). Data sanity-checked against reality: Suárez tops La Liga 2015/16 at
40, Ronaldo 35 goals / 29 non-pen (6 pens — matches the earlier CR7 check), and Fabinho surfaces
as a **defender with 6 goals, all penalties** — the exact Sergio-Ramos-style outlier the feature
was built to expose. **Not yet eyeballed in a real browser** — low risk (stock `st.dataframe`, not
custom matplotlib), worth a glance next session before deploy.

Tests **66 green** (65 + the new penalty-split test). `app_data/player_per90.parquet` rebuilt
(1511 players, unchanged count — one new column). Backlog items #2 (xG in a broad view) folded in
here; #3 methodology expander, #4 goalkeepers, #5 clickable drill-down still open.

---

## 2026-07-08 — real-browser verification of both app views; "black screen" is environment, not code

Guilherme reported running `streamlit run app.py` locally and seeing "nothing but a black screen,"
and asked for a last real-browser peek + a docs sweep before the next session.

**Drove the running app with Playwright-over-Edge** (the documented ML_TOOLING.md recipe:
`channel="msedge"`, tall viewport, wait for WebSocket content) and screenshotted both views:
- **Player explorer** renders correctly — dark theme, sidebar controls, dark radar chart, orange
  "players like X" bar chart, signature-stat cards, finishing panel (checked live on Aaron
  Cresswell). No exception, no white/black chart.
- **Leaderboard** renders correctly — sortable table, Goals-desc default (Suárez 40, Zlatan/Higuaín
  36, Ronaldo 35/29), xG populated only for Premier League players (Kane 20.8, Agüero 17.5, Vardy
  20.7) and `None` elsewhere, exactly as designed.

**Conclusion: the app is not broken.** The black screen is a client-side/environment issue on
Guilherme's machine, not a code bug — the same server renders fine to headless Edge here. Most
likely Streamlit's content never arrived over its WebSocket (content is delivered *after* the page
`load` event; if the WebSocket is blocked — Avast web-shield on localhost, a stale cached tab, or
looking before it connected — the dark page shell shows with no content). Suggested fixes for next
run: hard-refresh (Ctrl+Shift+R), try another browser, confirm the `streamlit run` process is still
alive and the right `localhost` URL is open, and temporarily disable Avast's web shield. Logged as
an environment gotcha in [ML_TOOLING.md](ML_TOOLING.md).

**Minor cosmetic noted, not changed:** blank xG cells render as the literal `None` (Streamlit shows
`NaN` in a `NumberColumn` that way) rather than a dash — honest and explained in the caption, but a
candidate polish later. No code change this pass; verification + docs only, tests still **66 green**.

---

## 2026-07-09 — Phase 4c mostly done: Module A generalisation across 3 of 4 held-out tournaments

Picked up the model-track backlog (not the app UX one): Phase 4c was the one remaining open item
in Phase 4 — Copa América 2024, FIFA World Cup 2022, and Africa Cup of Nations 2023 were pulled
back on 2026-07-04 but never scored against the trained xG model, leaving EURO 2024 as the only
held-out generalisation evidence anywhere in the docs.

**Design call: report per-tournament, don't pool.** `config.TEST_SETS` (still `[EURO_2024]`) and
the headline `0.765` test ROC-AUC every doc quotes are untouched on purpose — folding four
structurally different tournaments (a settled European field, a smaller CONMEBOL sample, a
different tactical culture, etc.) into one aggregate number would answer a coarser question than
the honest one Phase 4c actually asks: does the model generalise *evenly*? New
`config.GENERALISATION_TEST_SETS` (EURO 2024 + the three Phase 4 tournaments) is scored
separately per competition by a new `models.evaluate_by_competition` (fits once on `TRAIN_SETS`,
then slices the combined held-out table by `competition_id`), assembled into
`metrics.json`'s new `xg_generalisation` section by `metrics.compute_generalisation_metrics`, and
plotted by a new `visualisation.plot_xg_generalisation_bar` (invoked the dataviz skill first: a
magnitude comparison across a handful of named categories is a single-hue bar chart, not a
categorical palette — direct ROC-AUC labels at each tip, a dashed no-skill/0.5 reference line,
sample size folded into the label itself since a small held-out sample is exactly the caveat that
shouldn't be missable). `pipeline.py` gained a `build_generalisation_table` step (same
cache-or-rebuild pattern as the existing shot tables) and now writes
`outputs/xg_generalisation_by_tournament.png`; `manifest.py`'s default dataset list now includes
the three new tournaments too (deduped against `TEST_SETS`, since `GENERALISATION_TEST_SETS`
overlaps it on `EURO_2024`).

**The actual finding is a good one, not just a wiring exercise:** EURO 2024 (0.765) turns out to be
the *floor*, not a fluke — the same model scores 0.808 on FIFA World Cup 2022, 0.807 on Africa Cup
of Nations 2023, and 0.763 on Copa América 2024 (751 shots, the smallest sample of the four, flagged
as such). The honest story sharpens from "the model holds up reasonably on one tournament" to "the
model holds up as well or better everywhere tested" — a stronger generalisation claim than the
single EURO 2024 number alone supported, and worth surfacing over README's/CLAUDE.md's headline
number rather than replacing it.

**Women's EURO 2025 stays unwired — a real rate limit, not a data problem.** Attempted the pull
(never previously cached, unlike the other three) and hit persistent `429 Too Many Requests` from
`raw.githubusercontent.com` on the first or second match across several retries spaced minutes
apart — this didn't clear the way the one-off `IncompleteRead` from the original Phase 4 pull did.
Left genuinely unwired rather than forcing it or guessing at a fix; logged in
[ML_TOOLING.md](ML_TOOLING.md). The resumable per-match cache means a later session's retry picks
up wherever this one stopped, at no extra cost.

Notebook 02 is deliberately untouched — same precedent as Phase 4a/4b (the notebook stays the
fixed single-competition/single-tournament teaching example; the wider multi-dataset checks live in
`src`/`metrics.json`/`pipeline.py` only). +6 tests (`evaluate_by_competition`,
`compute_generalisation_metrics`, `build_metrics`'s new optional section, `build_generalisation_table`'s
cache logic) — **72 green** (66 → 72). Full `python -m src.pipeline` run regenerated `metrics.json`
and `data/manifest.json` against real data (not synthetic-only tests) — every dataset now shows
`n_cached_locally == n_matches`, confirming no partial/rate-limited state leaked into what's
actually wired in.

**Status language corrected same session** (Guilherme flagged it): calling Phase 4/4c "✅ Done"
overstated it while Women's EURO 2025 stays unwired — downgraded to 🟡 "3/4 tournaments wired"
across CLAUDE/INITIATIVE/ROADMAP/this file. **One further retry attempt, later the same session**
(time-boxed per an explicit "don't waste time on it" ask): still `429`, and this time even
`sb.matches()` (metadata, not an event pull) was already rate-limited — a broader block than the
first attempt showed. Stopped after one try; logged in [ML_TOOLING.md](ML_TOOLING.md). Status
unchanged: still 3/4, still resumable for free whenever the limit clears.

---

## 2026-07-09 (cont.) — Phase 8 deployed to Streamlit Community Cloud (Phase 8 now fully ✅)

Same-day continuation, ahead of the ~2026-07-11 friend demo. Guilherme deployed `app.py` himself
via Streamlit Community Cloud's "New app" flow; I verified beforehand that the repo was actually
ready (pinned `requirements.txt`, committed `app_data/*.parquet`, no secrets needed since the app
reads only static local artifacts, no live StatsBomb pulls at runtime) and flagged one real risk in
the deploy form: `app.py` imports `src.similarity` → `src.data_loader`, which imports `kloppy` at
module level even though the app itself never calls it — `kloppy` is the heaviest/least-common
dependency in `requirements.txt`, so a build failure would likely start there.

**Set Python version to 3.10 in the deploy's advanced settings, overriding Cloud's 3.14 default.**
Every pinned dependency was tested against 3.10 locally; deploying on a newer interpreter risked
missing wheels for `kloppy`/`pyarrow`/`statsbombpy`, forcing an unplanned dependency-bump-and-
reverify right before the demo for zero functional gain. Recommended *against* actually modernising
the project's Python target for the same reason when Guilherme asked — added as a low-priority
Phase 9 opportunistic backlog item instead (see ROADMAP.md), explicitly not now.

**Live at [gpfootball-analytics-portfolio.streamlit.app](https://gpfootball-analytics-portfolio.streamlit.app)**,
confirmed rendering correctly by Guilherme in a real browser — the strongest verification yet,
stronger than the local Playwright-over-Edge check from 2026-07-08. README now links it at the top
next to the CI badge. Phase 8 is now fully ✅ done; the only work left in the whole initiative is
Phases 5–7 and the small app-UX backlog in CLAUDE.md's Current Status.

---

## 2026-07-09 (cont. 3) — doc-freshness enforcement: a git hook + CI backstop, not just a rule

Guilherme caught, twice in the same session, that the "log obstacles/findings as they happen"
convention in CLAUDE.md's Session Workflow was being followed inconsistently (a retry attempt went
unlogged; doc edits sat uncommitted) — then asked for an actual **mechanism**, not just a
restatement of the rule, since relying on memory had just visibly failed.

**Built two backstops, deliberately not just more prose in CLAUDE.md:**
- `.githooks/pre-commit` — blocks a commit touching `src/`/`app.py`/`tests/`/`notebooks/` unless
  the commit also touches `docs/PROGRESS.md`, `docs/ML_TOOLING.md`, or `ML_LEARNING_LOG.md`.
  Escape hatch for real trivial commits: `DOC_CHECK_ACK=1 git commit ...` (kept distinct from
  `--no-verify`, which would skip every hook, not just this one check).
- `.github/workflows/tests.yml`'s new "Check evolving docs were touched" step — the same check
  against the push/PR diff, as a non-blocking `::warning::` annotation, so the mechanism still
  fires even if the local hook was never enabled (a fresh clone doesn't auto-activate hooks).

**Enabling the hook is itself a persistence decision, not a passive doc edit** — the sandbox's own
auto-mode classifier correctly paused on `git config core.hooksPath .githooks` (a mechanism that
runs on every future commit, not just this session) until Guilherme explicitly confirmed enabling
both. Verified all three code paths actually work before relying on them: a code-only staged change
correctly blocks (exit 1, printed the exact violating files); `DOC_CHECK_ACK=1` correctly overrides
(exit 0); staging a real log-file touch alongside the code change correctly passes (exit 0) —
tested via scratch edits to `src/config.py`, fully reverted after, not left staged or committed.

Documented in `CLAUDE.md`'s Session Workflow ("This is enforced, not just requested") rather than
just added silently — the point is that a future session (or a human contributor) can see *why*
a blocked commit is happening, not just hit a wall.

---

## 2026-07-09 (cont. 4) — Penalty info on the player page (backlog item #4 shipped)

Shipped the smallest of the four open items from `PRODUCT_SPEC.md`'s "Backlog from 2026-07-06
feedback": the single-player "Player explorer" page showed only `non_penalty_goals`, so a
penalty-taker's page looked like it had no penalty data even though the leaderboard's `goals`
total (incl. penalties) already existed. Presentation-only, no data/rebuild work, as anticipated —
`penalties = goals - non_penalty_goals`, both columns already on `player_row_full`.

Added a `st.caption` right under the existing "Season totals..." caption (`app.py`, after the
signature-stats metric-card loop): `"Goals (incl. penalties): {total}{penalty_note}"`, only
rendered when `total_goals > 0` (skips the line entirely for non-scorers rather than showing a
"0 goals, 0 from penalties" line on every defender/GK page).

Verified end-to-end, not just unit-tested: ran `streamlit run app.py` locally and drove it with
the Playwright-over-Edge recipe from `ML_TOOLING.md` (system Edge via `channel="msedge"`, since
`playwright install chromium` still fails on this machine). Confirmed Fallou Diagne (Rennes,
`goals=5`, `non_penalty_goals=3`) renders `"Goals (incl. penalties): 5 (2 from penalties)"`, and a
true zero-goal player (Abdul Rahman Baba, Chelsea) shows no such line. Screenshot matched — caption
sits directly under the signature-stat cards as the backlog entry expected. Full `pytest` suite
(72 tests) still green — no test coverage existed for `app.py` itself (a Streamlit script, not a
`src/` module), so this was verified live, not via the suite.

Three items remain open in the backlog: clickable "similar player" drill-down, goalkeepers wired
into the app, and the "Under the hood" methodology expander rework (still explicitly on hold).

---

## 2026-07-09 (cont. 5) — Clickable "similar player" drill-down (backlog item shipped), and a real bug caught by actually clicking it

Shipped the second open backlog item: clicking a row in the "Players like X" → "Table view"
table now jumps the whole page to that player (radar, signature stats, similar-players list, xG
all recompute for the new player) instead of being a static, unclickable table.

**Mechanism** (`app.py`): a row click sets `st.session_state["jump_to_player"] = (player, team)`
and calls `st.rerun()`. A new block at the very top of the script — before any widget is
created — checks for that key and, if present, pre-seeds the sidebar position/competition
filters, the search box, and the player-picker selectbox's session_state so the next run lands
directly on the target player with no stale filter hiding them. This is the only point Streamlit
allows a script to set a widget's value programmatically: session_state for a widget's `key` must
be written *before* that widget's `st.xxx(key=...)` call in the same run.

**A real bug, caught only by actually driving the click with Playwright, not by reading the code:**
the first version gave the "Table view" dataframe a fixed `key="similar_table"`. Streamlit
persists a dataframe's row-selection state in session_state by key across reruns — so after
landing on the new player's page, the *same* key's table rendered with row 0 still marked
selected from the previous click, which immediately re-triggered another jump to whoever *that*
player's own most-similar match was, cascading indefinitely. Static analysis / reading the diff
would not have caught this — it only showed up as visibly inconsistent, non-settling page state
under a real click. Fixed by scoping the key to the current player/team
(`key=f"similar_table_{player_name}_{team_name}"`), so each player's table is a fresh widget
instance with no carried-over selection. Re-verified after the fix: clicked twice in a row
(Fallou Diagne → Aïssa Mandi → back to Fallou Diagne, their mutual nearest match) and confirmed
the page settles to one consistent state each time rather than continuing to jump.

Verified live end-to-end via `streamlit run app.py` + the Playwright-over-Edge recipe
(`ML_TOOLING.md`) — canvas-based `st.dataframe` grids aren't clickable via normal DOM locators
(no real `<input>`/`<summary>` elements; row selection and the expander toggle are drawn on
`canvas`, testid `data-grid-canvas`), so verification clicked raw pixel coordinates inside the
canvas bounding box rather than a semantic locator. Full `pytest` suite (72 tests) green
throughout — no test coverage exists for `app.py` itself, this was live-verified only.

One open follow-up, not blocking: a fixed-key expander (`st.expander("Table view...")`, no `key=`)
appears to inherit its previous open/closed state across the jump in some cases and not others,
observed inconsistently during testing. Cosmetic only (worst case: expander shows collapsed after
a jump, one extra click to reopen) — not a correctness bug, not chased further this session.

---

## 2026-07-13 — Pitch-prep pass: app "About / how to use" banner, market-value data spike

Guilherme pitched the project to a colleague today; asked to review the backlog, prep pitch/
roadmap talking points, and make the live app more self-explanatory (a description of the
framework + how to use it, "máximo de informação possível") before the demo.

**Backlog reviewed, nothing shipped from it this session** (all three items are still open, on
purpose — see `PRODUCT_SPEC.md`'s "Backlog from 2026-07-06 feedback"): goalkeepers not wired into
the app, "Under the hood" methodology expander still flagged low-value/on hold, one cosmetic
expander-state follow-up from the drill-down work. Talking points and a demo script (leaderboard →
player explorer → similar-player click-through → finishing panel → credibility numbers →
roadmap) were prepared directly in chat, not saved as a repo doc — a one-off presentation aid, not
project documentation that needs maintaining.

**`app.py` gained a main-pane "About" banner**, rendered above both views (Player explorer and
Leaderboard) right after the sidebar title block: a one-line framework summary, a two-column
explanation of the two lenses (similarity/scouting, xG/valuation), a 4-tile `st.metric` row (xG
ROC-AUC, competition count, player count, test count — reusing the same metric-card idiom already
used for signature stats, not a new pattern), an expanded-by-default "How to use this app" 7-step
guide, and a GitHub link. Deliberately did **not** touch the existing "Under the hood" expander —
still explicitly on hold per the 2026-07-06 feedback backlog, and this pass's ask (more *framework*
explanation) doesn't supersede that hold, which was about *methodology plot* redesign specifically.

Verified live via `streamlit run app.py` + the Playwright-over-Edge recipe (`ML_TOOLING.md`):
screenshotted both views. First Leaderboard screenshot showed leaderboard content *and* stale
Player-explorer content both on screen at once — not a real bug, confirmed by re-shooting with a
longer post-click wait (4s vs. 2s): Streamlit doesn't prune trailing elements from the previous run
until the new run fully finishes, so a screenshot taken mid-transition can catch old + new content
overlapping. Worth remembering next time a click-driven verification looks inconsistent — wait
longer before concluding it's a product bug.

**Mid-session ask: could the app show market value next to similarity matches?** Researched rather
than guessed. Finding: a maintained, weekly-refreshed open dataset
([dcaribou/transfermarkt-datasets](https://github.com/dcaribou/transfermarkt-datasets), also on
Kaggle) has a dated `player_valuations` table — so the data itself isn't the blocker, contrary to
the instinctive assumption that this would need scraping from scratch. The real cost is matching
StatsBomb player identities to Transfermarkt's (no shared ID — a name-resolution problem: accents,
birth-name-vs-shirt-name, same-name collisions) plus picking the right valuation snapshot per
season and a ToS caveat (the upstream dataset is itself built by scraping, so legality is inherited
not cleared). Real engineering, not a config line — logged as a scoped future item, not built now:
see [DATA.md](DATA.md#market-value-transfermarkt--flagged-2026-07-13-not-started) for the full
assessment and [ROADMAP.md](ROADMAP.md) Phase 9 for the pointer.

No `src/`/model/test changes this session — presentation and docs only. Full `pytest` suite
untouched (still 72 green, not rerun since nothing in `src/` changed).

---

## 2026-07-13 (cont.) — "About & Roadmap" promoted to its own tab; headline numbers refactored off decimals

Follow-up feedback on the same day's pitch-prep pass, three asks: (1) the S1–S9 vs. Phase 0–9
numbering was genuinely confusing — clarified directly in `docs/ROADMAP.md` (a note right above
the S1–S9 table) rather than just re-explained in chat, since the next person to open that file
hits the same confusion; also wrote `docs/PITCH.md` so the pitch script has an actual file path.
(2) Keep "Under the hood" but make it less prominent, with suggestions for new sections. (3) A
feasibility read on doing this now vs. next session — answered "there's time, do it," plus:
promote the suggested "roadmap teaser" into its own full tab (an "About-me"-style project page),
and refactor every headline stat off decimal ML scores (ROC-AUC, silhouette) onto whole-number
counts — "I need to be able to justify these numbers," decimals only where the methodology
explaining them lives.

**`app.py` restructure:** the sidebar `view` radio gains a third option, **"About & Roadmap"**
(`render_about_and_roadmap`), replacing the previous always-on-every-page main-pane banner (which
repeated the same essay above both the Player explorer and Leaderboard views). That banner is now
a one-line caption pointing at the new tab instead. The new tab holds: the two-lens framework
explanation, a "What's been built" stat row, the FRAMEWORK.md worked example ("how the two lenses
combine"), the "How to use this app" guide, a plain-language "what's shipped / what's next"
summary, and a collapsed **"Methodology"** expander — the only place decimal stats live now,
each one explained inline (what ROC-AUC means, the baseline ladder, the per-tournament
generalisation table + `plot_xg_generalisation_bar` chart, i.e. the app's first use of that chart —
it existed in `metrics.json`/`src/visualisation.py` since Phase 4c but was never wired into the UI
before). The per-player "Under the hood" expander (bottom of the Player explorer page) is slimmed
to a one-line pointer at the new tab plus the one thing genuinely specific to that page: the
current position group's live silhouette curve.

**Headline numbers are now whole counts, not decimals:** "What's been built" shows Competitions
(6), Players in the pool (1,511), Shots evaluated (15,528 = 10,824 trained + 4,704 held-out across
4 tournaments), Tournaments tested on (4) — no ROC-AUC/silhouette figure appears outside the
Methodology expander anywhere in the app. `docs/PITCH.md` refactored the same way: a "Key numbers
to lead with" whole-number section, and the decimal ROC-AUC/generalisation-range numbers moved to
a new "Methodology backup — only if asked to justify the model" section.

**Backlog-only, not built** (explicit ask): a side-by-side two-player comparison view — logged in
`ROADMAP.md`'s Phase 9 opportunistic list, no code.

Verified live via `streamlit run app.py` + Playwright-over-Edge across all three views. Hit the
same stale-trailing-content timing artifact as the earlier pass today (switching to "About &
Roadmap" right after page load showed old Player-explorer content — shot map, old "Under the hood"
— still rendered below the new tab's content); confirmed harmless by re-shooting with a longer wait
(6s) both from a warm session and a fresh page load — clean either way. Full `pytest` suite still
**72 green** (no `src/` changes, only new imports of already-tested `visualisation.plot_xg_generalisation_bar`).

---

## 2026-07-13 (cont. 2) — Doc-hygiene pass: INITIATIVE.md's Log was duplicating PROGRESS_ARCHIVE.md

Guilherme flagged, before committing, that `INITIATIVE.md` seemed to carry the project's logs "in
full" and asked whether that was too heavy — he remembered a separate history file for that (there
isn't one by that name; he meant `PROGRESS_ARCHIVE.md`). Checked rather than assumed: `INITIATIVE.md`
was 203 lines, its "Log" section repeating the same milestones as full paragraphs already fully
covered, in more detail, in `PROGRESS_ARCHIVE.md` (which has no size cap of its own and was already
852 lines). Confirmed every dated INITIATIVE.md log entry has a matching, more detailed entry in
PROGRESS_ARCHIVE.md before trimming, so nothing was lost — genuine duplication, not two views of
different information.

**Trimmed `INITIATIVE.md`'s Log to a one-line-per-milestone index** (203 → 89 lines), each line
pointing at PROGRESS.md/PROGRESS_ARCHIVE.md for the narrative. Matches the file's own stated
purpose ("this is the where-are-we tracker," not a second history) and removes a two-logs-must-
stay-in-sync-by-hand failure mode.

Also asked to make sure all the relevant `.md` files were actually current, not just the ones
directly asked about — checked each:
- **`docs/ML_TOOLING.md`**: a real gap. This session hit the same Playwright-view-switch
  stale-content timing artifact twice (Leaderboard, then About & Roadmap) but it had only been
  written up in PROGRESS.md's narrative, not logged as the reusable tooling gotcha it actually is.
  Added a new entry (placed next to the existing Playwright-over-Edge recipe).
- **`ML_LEARNING_LOG.md`**: nothing to add — this session touched no `src/` code, no model, no
  data; that log is for modelling/data gotchas specifically, and there weren't any.
- **`CLAUDE.md`**: the "Next (open backlog)" line still called the "Under the hood" rework an open
  item — stale as of this session's own earlier work. Updated to mark it done, added the
  2026-07-13 pass to the Active Initiative narrative, and fixed two unrelated small drifts noticed
  while in there: the Repository Layout's test count said "61" (actually 72 — this number is
  deliberately excluded from the metrics.json doc-lint check per Phase 3b, so it can drift
  silently), and its one-line descriptions of `ROADMAP.md`/`PROGRESS.md`/`PROGRESS_ARCHIVE.md` were
  stale summaries from when those files held different content. Also added the new `PITCH.md` to
  the layout listing.
- **`docs/PRODUCT_SPEC.md`**: the "Under the hood... flagged as low-value, under review" backlog
  bullet was the exact item this session's earlier pass had already shipped — marked
  `[DONE 2026-07-13]` with what actually got built, matching the `[DONE ...]` convention the other
  backlog bullets in that same list already use.

No `src/`/test changes; full `pytest` suite re-run after all doc edits, still **72 green** (docs
can't break tests, verified rather than assumed).

---

## 2026-07-13 (cont. 3) — Goalkeepers wired into the app; Leaderboard copy expanded

Guilherme had a few hours left before the pitch and asked to attack the near-term backlog —
specifically anything that could visibly show up on screen, naming goalkeepers first — plus a
fuller Leaderboard description (it had 2-4 lines of small text) and a visual pass over every page,
backlog anything too big.

**Goalkeepers wired in, both layers.** `src/app_data.py` gained `_build_combined_gk_table`
(mirrors `_build_combined_similarity_table` but via `build_goalkeeper_per90_features`, same
`config.SIMILARITY_SETS` pool — no `config.py` change needed) and `build_app_artifacts` now
concatenates it onto the outfield table (`pd.concat` aligns columns automatically; outfield-only
columns are NaN on goalkeeper rows and vice versa). **124 goalkeepers** now in the pool (1,511 →
1,635 players total). `app.py` gained a 4th position-filter option, a `Goalkeeper` entry in
`SIGNATURE_STATS_BY_POSITION`, a `save_pct` caption where outfield players get the penalty
breakdown, and — the real restructuring — moved the `radar_axes` sidebar widget to render *after*
the player is picked (its options now depend on position group, which wasn't knowable at the old
call site) and introduced `position_feature_columns`/`position_action_columns` so the percentile
table, "All per-90 stats" expander, and `find_similar_players` call all branch correctly instead of
hardcoding the outfield columns. **Deliberately not clustered** — no K/silhouette decision made for
goalkeepers, so no style-archetype layer for them yet; "players like X" still works since
`find_similar_players` ranks by raw distance, not cluster membership.

**A real bug, caught by Streamlit's `AppTest` harness, not by reading the diff:**
`build_goalkeeper_per90_features` (written 2026-07-05) only returned `_p90` rate columns — unlike
the outfield builder, which always kept the raw season total *and* the rate. Invisible for over a
week because nothing had ever called it; the first goalkeeper pick in the app crashed with
`KeyError: 'saves'` in the signature-stats loop. Scripted `AppTest` against a real goalkeeper
selection (`position_filter=Goalkeeper` → pick the first match → check `.exception`) caught it in
seconds, far faster than a manual browser click-through would have. Fixed by adding
`GK_ACTION_COLUMNS` to the function's `keep_columns`, same pattern as the outfield builder — logged
in ML_LEARNING_LOG.md, since it's a data/feature-engineering gap, not a tooling one.

**Leaderboard page got a real description**, not just a caption: what the view is for (vs. the
Player explorer), a "what to look for" list per column (Goals vs. Non-pen goals, xG/G-xG, the new
Goalkeeper row's blank columns), replacing the previous 1-line caption.

**Full visual review, not just the goalkeeper path:** re-verified the Player explorer (a normal
outfield player, Harry Kane — zero regression from the radar-axes move), the Leaderboard (with the
Goalkeeper filter on), and the About & Roadmap tab (whole-number tiles auto-updated to 1,635
players) via Playwright-over-Edge. Nothing else needed fixing or backlogging this pass — the
Player explorer/Leaderboard/About & Roadmap trio already got a thorough pass earlier the same day.

**Self-inflicted hiccup, logged so it isn't repeated:** launched two overlapping
`python -m src.app_data` rebuilds without waiting for the first one to finish, which then
contended with each other for ~15 minutes before either produced output; killed both and ran one
clean invocation, which succeeded immediately after. Not an environment gotcha worth a
ML_TOOLING.md entry (self-inflicted by not waiting on the background task), but worth remembering:
wait for one rebuild to finish before starting another.

`config.py` untouched (reused `SIMILARITY_SETS` as-is); no new pytest tests added for the
`app_data.py`/`app.py` wiring itself, consistent with existing precedent (neither file has any test
coverage — `build_player_per90_features` itself is only exercised via monkeypatching in
`test_pipeline.py`, not a direct schema test). Full `pytest` suite re-run after the `similarity.py`
fix, still **72 green**.

---

## 2026-07-13 (cont. 4) — Visual/brand pass: Leaderboard filters, Player explorer intro, brand identity, About & Roadmap expansion

Same-day follow-up after the goalkeeper wiring below. Guilherme asked for four things: filter the
Leaderboard by name/position, improve the Player explorer page's intro, make the sidebar/page
headers more visually developed with an appealing icon/brand/slogan, and expand About & Roadmap
with the data used, the methods, and where the models are headed next.

**Leaderboard filters.** `render_leaderboard` (`app.py`) gained an in-page name search
(`st.text_input`) and a position `st.multiselect` (defaulting to all options) above the table —
additive to the sidebar's shared position/competition filters, not a replacement, since the
sidebar narrows the whole pool (shared with Player explorer) while these two are scoped to
Leaderboard browsing itself. Empty-selection and no-match states both handled (a warning, not a
crash).

**Player explorer intro.** The page previously opened straight into a bare search box with no
title or explanation at all. Now opens with a proper header + a short markdown paragraph naming
every panel on the page (signature stats, radar, "players like X," Finishing).

**Brand identity.** New `BRAND_ICON = "⚽"` / `SLOGAN = "Scout by data, not by reputation."`
constants, threaded through: the browser tab (`st.set_page_config(page_icon=...)`), a new
`render_page_header()` helper (title on the left, a small icon+slogan badge in the top-right —
used by the Leaderboard, Player explorer, and every per-player page), and a rebuilt sidebar (brand
header, two live `st.metric` quick-facts — Players, Competitions — computed from `per90`, not
hardcoded, a "New here? Start with About & Roadmap" pointer, and a GitHub source link).

**About & Roadmap expansion.** Two new always-visible sections: "Data used" (the actual
competitions/seasons feeding each model — similarity pool, xG training set, the 4 generalisation
tournaments, SkillCorner) and "How each model works" (plain-language K-means/Euclidean-distance/PCA
for similarity, logistic regression for xG). Both are prose/dataset-name content with no bare
decimals, so they don't collide with the whole-number-headline rule the "Methodology" expander
already follows (see the 2026-07-13 cont. 2 entry above for that rule's origin). The "what's next"
roadmap paragraph also grew a third tier, "**A third lens, not started**," naming Module C
(Performance Under Pressure) explicitly — it hadn't appeared anywhere in the app before this pass,
only in MODULES.md/ROADMAP.md.

**Verification:** a scripted `AppTest` pass over all three views plus both new Leaderboard filters
and a goalkeeper pick came back with no exceptions; Playwright-over-Edge screenshots of all three
pages confirmed the visual result matches intent (brand badge top-right of every header, sidebar
quick-facts, filters both populated and functional). Full `pytest` suite re-run, still **72
green** (no `src/` changes this pass, `app.py`-only).

---

## 2026-07-13 (cont. 6) — Goalkeeper clustering, cross-league similarity normalisation, and the Leaderboard "None" bug fixed

Three explicitly-scoped items from the top of this session, all shipped: goalkeeper style-archetype
clustering, cross-league normalisation for similarity (Phase 4b's original open item), and the
Leaderboard's long-standing blank-cell-shows-"None" cosmetic bug. Scoped before writing any code —
computed the real silhouette/elbow numbers on the actual production pools first (via scratch
scripts), rather than picking K or a normalisation design by assumption.

**Goalkeeper clustering.** No K-means/silhouette decision had ever been made for goalkeepers (wired
into the app 2026-07-05/07-13 with their own feature set, but "players like X" only ever ranked by
raw distance, no cluster label). Computed the elbow/silhouette curve on the actual 124-keeper
6-competition pool the app clusters (there's no single-league goalkeeper table to match the
outfield notebook's narrower scope against — goalkeepers only ever existed in the wide pool):
silhouette peaks at K=2 (~0.217, the same soft-continuum shape every outfield group shows). Kept
K=4 anyway, the same "archetype granularity over the metric's own preference" call already made for
outfield players, at a comparable silhouette value to theirs (0.155 vs. 0.133–0.153). Wired via a
new `src/app_data.py::_cluster_position_groups`, generalising the old outfield-only
`_add_cluster_labels` to take a group list and a feature-column list — goalkeepers and outfield
players now share one clustering code path and the app's Style archetype panel.

**Cross-league normalisation.** The similarity pool spans 6 competitions of very different
competitiveness (PL 2015/16 down to FA WSL 2023/24), and per-90 rates were being compared raw
across them. No external league-strength rating exists in this project's data (checked DATA.md's
SofaScore/FlashScore candidate-source note again — that's a standings-table source, not a
competitiveness index), so the honest, data-only fix is relative: `similarity.
normalize_within_competition` (new, `src/similarity.py`) expresses each per-90 stat as standard
deviations above/below the player's own competition's average before clustering or
`find_similar_players` ever compare across leagues. Checked whether this also changed the *K*
decision for the three existing outfield groups before shipping it — it didn't (silhouette still
peaks at K=2 for all three; K=4's value moves by ±0.02, not a material shift), which is the right
outcome: the fix should correct *which* players look similar, not accidentally retune how tightly
they cluster. Wired into `_cluster_position_groups` for both outfield and goalkeeper clustering, and
into `app.py`'s `find_similar_players`/cluster-profile calls via new `_lz`-suffixed feature-column
lists (`PER90_LEAGUE_Z_COLUMNS`/`GK_PER90_LEAGUE_Z_COLUMNS`). Radar axes, percentiles, and signature
stats deliberately stay on the raw per-90 rates — those are "how good is this player in real units"
displays, not a similarity computation, so a fan still reads an actual rate, not a z-score they'd
need to be taught to interpret. Copy updated throughout the app (Player explorer's "players like X"
caption, the Style archetype panel's explanatory text, "About & Roadmap"'s "How each model works"
and "What's already shipped, and what's next" sections, the Methodology expander's "Known
limitations" paragraph) to describe the real mechanism rather than the old "not yet designed"
language.

**Leaderboard "None" bug.** Three independent fixes were tried and verified live in the previous
session, none worked (full account in ML_TOOLING.md) — used `WebSearch` this time before attempting
a fourth blind fix, and found the real cause: a still-open Streamlit GitHub issue (#7360, "Allow
configuration of missing value placeholder in `st.dataframe`") confirms this Streamlit version
hardcodes a missing *numeric* cell to the literal text "None" with no config-level override —
consistent with why Styler `na_rep` and `column_config.NumberColumn`'s own `format=` both failed
regardless of how they were combined. The real fix has to happen at the data layer: `xG`/`G-xG` are
now hand-formatted `TextColumn`s (`f"{v:.1f}"`/`f"{v:+.1f}"`, `""` for missing) instead of
`NumberColumn`s, so there is no null numeric cell for the grid to special-case. The one
complication: G-xG's diverging background colour needs numeric input
(`Styler.background_gradient`), which can't run on the now-text column — worked around with a small
manual `_diverging_css` helper that samples the same colormap directly from the still-numeric
`xg_diff` values before they're overwritten by the display strings, applied via `Styler.apply`.
**Known, accepted trade-off, stated in a code comment:** these two columns now sort lexically when
a user clicks the header ("+10.5" sorts before "+4.2"), not numerically — there is no
`column_config` option in this Streamlit version to declare "sort by column A, display column B,"
so a perfectly numeric click-sort and a blank-for-missing cell aren't simultaneously achievable
here. The default row order (sorted by Goals) is unaffected.

**Verification.** Full `pytest` suite green (**75** — 72 unchanged + 3 new `test_similarity.py`
cases for `normalize_within_competition`: relative z-scoring across very different league
baselines, the zero-std/singleton-group guard, and grouping by an extra column). `python -m
src.metrics` regenerates `metrics.json` byte-identical (`git diff` empty) — this session's scope is
the app's wider multi-competition pool, not the notebook/pipeline's narrow single-competition one,
so the headline numbers every doc quotes are untouched by design. A scripted `AppTest` pass covered
all four position groups (including Goalkeeper, checking for the "Style archetype" subheader) and
all three views, plus the Leaderboard's all-blank-G-xG guard path (La Liga-only filter) — zero
exceptions. Playwright-over-Edge screenshots (system Edge, per the established recipe, at a wider
2000px viewport to fit every Leaderboard column) confirmed: zero literal "None" occurrences on the
Leaderboard with a La Liga-only filter (previously every blank cell in that view showed it); real
xG/G-xG values still render correctly with their diverging background colour intact; the goalkeeper
Style archetype panel renders a real 4-cluster readout ("skews high on Sweeper Actions... a style
shared with 33 other players") and a cross-league "players like X" match (an Italian Serie A
goalkeeper matched to a Premier League one).

**Docs updated:** MODULES.md (Module B's app-pool/goalkeeper/planned-upgrades paragraphs),
DATA.md (Phase 4 section), ML_LEARNING_LOG.md (two new dated Module B entries with the real
silhouette numbers behind both K decisions), ML_TOOLING.md (closed out the "None" bug entry with
the real fix and the GitHub issue reference), INITIATIVE.md (Log), ROADMAP.md (Phase 4b entry),
PITCH.md (open-backlog and "why isn't X done" sections), PRODUCT_SPEC.md (new dated section).

---

## 2026-07-13 (cont. 5) — Doc-interdependency review + a real feature/visual pass: Style archetype panel, percentile charts, Leaderboard colour

Opened the "bigger visual + docs pass" flagged at the end of the previous session with the doc
review first, as asked, then carried straight into app work rather than stopping to check back in
— per the open-ended framing ("scope isn't decided yet... open with that discussion"), reading all
docs surfaced concrete findings worth just fixing, and the app work followed the same "more than
visual — add real sections" brief.

**Doc review, all 16 `.md` files read end-to-end.** The cross-reference discipline holds up well
overall (the `metrics.json` doc-lint, `INITIATIVE.md` as the sole phase-table source, the
theory/tooling/decisions three-way split are all still clean) — four concrete things weren't:
(1) **`README.md` contradicted itself** — the live-demo link at the top implies a deployed, widened
app, but the body still said "not yet deployed" / "Premier League 2015/16 for v1" (both true before
2026-07-05/07-09, stale since). Rewritten with the real numbers (6 competitions, 1,635 players incl.
124 goalkeepers, live URL) and the repo-structure/Tech Stack sections updated (added `streamlit`,
pointed the `docs/` subtree at CLAUDE.md's index instead of hand-duplicating 3 of 12 files).
(2) **`CLAUDE.md`'s own Repository Layout omitted `docs/PRODUCT_SPEC.md`** despite it being actively
maintained and linked from three other docs — added. (3) **`ARCHITECTURE.md`'s Four Layers/Import
Graph never mentioned `app_data.py`** — the whole Phase 8 product-layer build step was invisible in
the one doc whose job is "how the pieces fit together"; added it as a third orchestration entry
point alongside `pipeline.py`/`manifest.py`/`metrics.py`, verified its actual imports via grep rather
than assumed. Also fixed a stale "future Streamlit app" phrase in the same file — it's deployed.
(4) **Two cross-doc line-number anchors (`MODULES.md#L57`, `MODULES.md#L53`) had already drifted to
the wrong section** (both pointed at Module B content instead of Module C — a real, demonstrable
consequence of using line anchors across files that get edited) — replaced all four markdown-to-
markdown line anchors repo-wide with heading anchors, which don't drift and (unlike `#Lxx`) actually
resolve in GitHub's normal rendered-markdown view, not just its blob/source view.

**App: two new features (not just visual), reusing existing computed data — no new modelling.**
Consulted the dataviz skill before writing chart code, per this project's own established habit;
manually verified the resulting orange/blue diverging pair against the dark panel surface (WCAG
contrast 4.89/3.23 respectively — Python computed, since `node` isn't installed here to run the
skill's own validator script) and confirmed against the skill's own anti-patterns doc that blue↔
orange is an explicitly endorsed diverging pair (blue↔aqua is the one it rejects, both cool).

- **New `plot_diverging_bar`** (`src/visualisation.py`) — one shared horizontal-bar function for
  "how does this compare to a baseline, direction and magnitude both matter" reads, parameterised by
  a reference value (50 for a percentile read, 0 for a z-score read) rather than two near-duplicate
  functions.
- **Style archetype panel** (Player explorer, outfield players only): `app_data.py` has computed a
  K=4 style-archetype `cluster` label per player since Phase 4, and `profile_clusters`
  (`src/similarity.py`) has existed since the notebooks needed it to name clusters ("ball-winning
  destroyer," etc.) — neither was ever surfaced in the live app. Now every outfield player's page
  shows *why* their cluster is what it is (top over/under-indexed stats as z-scores, plotted), plus
  a "Browse this archetype" expander listing other same-cluster players, clickable via the same
  jump-to-player mechanism the "players like X" table already uses. Goalkeepers skip this section —
  they aren't clustered yet (unchanged, known backlog item).
- **Percentile chart**: the "All per-90 stats" expander's plain sortable dataframe is now a
  percentile bar chart first (same diverging-bar function, reference=50), with the original
  dataframe kept as a nested "Table view" — matching the "every chart needs a table-view twin"
  convention `plot_similar_players_bar` already established.
- **Leaderboard**: G-xG now has a diverging background colour (orange over-performers, blue
  under-performers) via a pandas Styler + a small custom `LinearSegmentedColormap` blended through
  the dark panel colour, guarded on `notna().any()` so an all-blank filter (e.g. La Liga alone,
  outside Module A's flagship set) doesn't crash `background_gradient`'s vmin/vmax.

**A real, now-thoroughly-investigated open cosmetic bug, not fixed:** blank xG/G-xG cells render as
the literal text "None" (flagged as "candidate polish" back on 2026-07-08). Tried three independent
fixes this session (nullable `Float64` dtype, `Styler.format(na_rep=...)`, dropping
`column_config`'s own `format=`), each verified live against a freshly-restarted server — none
changed the "None" text, though the second attempt did confirm the Styler's format spec drives
*real*-value display. Conclusion: this Streamlit version's grid hardcodes missing numeric cells to
"None" regardless of Styler/column_config settings. Logged in full in
[ML_TOOLING.md](ML_TOOLING.md), including a false-start note (a plain browser reload doesn't
guarantee a dev server picked up an on-disk change — a full process restart does).

**Verification:** full `pytest` suite green throughout (**72**, unchanged — no `src/` logic
changed beyond the additive `plot_diverging_bar`, which isn't unit-tested, matching this codebase's
existing precedent of not testing plotting functions). A scripted `AppTest` pass covered all four
position groups plus all three views, zero exceptions. Playwright-over-Edge screenshots (system
Edge, per the established recipe) confirmed the new archetype panel, percentile chart, and Leaderboard
colour all render correctly across a defender, a goalkeeper (correctly skips the archetype section),
and the Leaderboard view.

**Backlog, deliberately not built this session (needs new model/code work first — logged, not
built):** goalkeeper clustering (style-archetype panel above is outfield-only until that lands),
cross-league similarity normalisation, a side-by-side two-player comparison view, market-value
integration (blocked on entity resolution, not data), a multi-season "player career" view (needs
new lineups pulls for the Barcelona seasons or similar). All pre-existing Phase 9/backlog items,
unchanged in scope by this session — no new backlog items were identified beyond what INITIATIVE.md/
ROADMAP.md/PITCH.md already tracked.

---

## 2026-07-14 — Market value (Transfermarkt) + two-player Compare view

Continuing straight on from the previous session's three fixes: picked up two of the three
remaining backlog items named explicitly at the start of this pass (market-value integration,
side-by-side comparison view), deliberately stopping short of the third (a multi-season "player
career" page — needs new data pulls, out of scope here).

**Market value.** Researched `dcaribou/transfermarkt-datasets` properly before writing any
matching code — confirmed real network access (Python via the Bash tool has it; only Git Bash's
own shell-level `curl` doesn't, a refinement of an older, over-broad ML_TOOLING.md note), found the
real schema (`players`/`player_valuations` tables, dated valuation history), and hit a real `403`
from the hosting CDN that turned out to be User-Agent sniffing, not an auth problem (see
ML_TOOLING.md). Built `src/market_value.py`'s entity resolution — exact name match first, then a
token-subset fallback for "StatsBomb logs the full legal name, Transfermarkt the popular one." The
first version of that fallback (rank candidates by raw token count) was validated against real
data before shipping, not assumed correct, and it genuinely failed: it nearly matched Neymar to an
unrelated real player, "Júnior Santos," because common Portuguese surname tokens ("Santos",
"Junior") outscored the correct, much rarer "neymar" token under a naive count-based rule. Fixed
by weighting tokens by inverse corpus frequency instead of raw count — full account, including a
second bug (a name-construction particle like "de" winning a match by default when it was the only
candidate), in ML_LEARNING_LOG.md. Final result, verified against real 2015/16-era valuations for
every star player checked (Messi, Ronaldo, Neymar, Suárez, Kane, Agüero, Ibrahimović, Higuaín):
**1,215 of ~1,344 players matched (~90%)** across the four men's competitions in the pool — checked
directly, not assumed, that this Transfermarkt mirror has zero women's-football coverage at all,
so Frauen Bundesliga/FA WSL players are skipped outright rather than attempted-and-failed. Wired
into `app_data.build_app_artifacts` as a new `market_value.parquet` artifact (its own,
independently-rebuildable step — `with_market_value=False` skips it for an offline dev build) and
shown in three places: a player's own page, the "players like X" table, and a new Leaderboard
column (formatted with the same hand-formatted-text-column pattern the previous session's "None"
fix established, to avoid reintroducing that exact bug for a third nullable column).

**Compare players.** A new sidebar view — two independent player search/pick widgets (mirrors the
Player explorer's own pattern) pulling from the whole unfiltered pool, since a comparison across
positions/competitions is a reasonable thing to want (e.g. "is this expensive winger really worth
more than that cheap forward"). Market value and a Finishing panel always compare directly;
signature stats, an overlaid radar (new `visualisation.plot_player_radar_comparison`, built on
mplsoccer's own `draw_radar_compare` — no need to hand-roll a two-polygon radar), and a percentile
table only render when both picks share a position group, with a plain-language info message
explaining why when they don't.

**Verification.** Full `pytest` suite green (**86** — 75 unchanged + 11 new
`tests/test_market_value.py` cases, several reproducing the real matching bugs above as regression
tests: the Santos/Junior collision with a padded synthetic corpus matching the real one's token
frequencies, the particle-only false match, a genuine two-real-players ambiguity correctly left
unresolved). A scripted `AppTest` pass covered the Compare players view (same-position and
cross-position picks, checking for the right subheaders/info-message) and a market-value caption
render on a real player's page — zero exceptions. Playwright-over-Edge screenshots confirmed: a
real Messi-vs-Ronaldo comparison renders a correct blue/orange radar overlay and a "Cristiano
Ronaldo dos Santos Aveiro is valued €10.0M less than..." caption; a Forward-vs-Goalkeeper pick
correctly shows the cross-position info message and skips the radar section without an exception;
zero literal "None" text anywhere in either new feature; the Leaderboard's new Market value column
renders correctly (including a genuinely blank cell for the one La Liga forward whose name
matched two different real Transfermarkt players — left unresolved by design, not a bug). One real
screenshot false alarm on the way, immediately recognised rather than chased: a Leaderboard
screenshot taken right after a view switch showed stale Compare-players content underneath — the
exact documented Playwright timing artifact from a previous session (ML_TOOLING.md) — reshot with
a longer wait and it rendered cleanly. `python -m src.metrics` regenerates `metrics.json`
byte-identical throughout (this session's scope never touches the notebook/pipeline's narrow
single-competition numbers).

**Docs updated:** DATA.md (new "Transfermarkt Market Value Data" section, replacing the old
"flagged, not started" research-spike note; Cache Files table), MODULES.md (new Module B
paragraph), FRAMEWORK.md (two Out of Scope notes — modelling vs. displaying a market value is a
real distinction now, not just a future one), ML_LEARNING_LOG.md (the rarity-weighting entity-
resolution lesson), ML_TOOLING.md (the R2/User-Agent gotcha, and the Git-Bash-vs-Python-network
clarification), ROADMAP.md (Phase 9 list), PITCH.md (demo script, key numbers, roadmap, "why isn't
X done" sections), PRODUCT_SPEC.md (new dated section), app.py's own "About & Roadmap" copy (Data
used / How to use / What's shipped sections).

---

## 2026-07-14 (cont.) — Search-box UX fix, Style archetype rework, percentile direction bug

Guilherme's ask: focus a pass on the webpages themselves — Style archetype "is boring and
confusing with that delta/beta (Greek letter)"; percentiles "not good at giving perception of
good/bad performance"; and "more real webpage behaviour in search boxes (inline suggestion/real
time suggestion) — try and 'play' with the webpage to see what I mean." App was already running
locally; used it directly (Playwright-over-Edge against the live `localhost:8501` server, not just
reading the code) to find and verify each issue before fixing it, per the "actually drive the app"
lesson ML_TOOLING.md already has on file from two earlier sessions.

**Search boxes.** Typing into the existing `st.text_input` + `st.selectbox` combo (Player explorer,
both Compare players pickers) produced no visible change until Enter/blur — confirmed live: typed
"mess" and the match count and dropdown both sat frozen on the old query. Replaced with a single
`st.selectbox` per search box (its dropdown already does instant client-side type-to-filter, no
server roundtrip) — same interaction as VS Code's Quick Open or GitHub's file finder. **This
revisits a shape PRODUCT_SPEC.md records as already tried and explicitly rejected once**
(2026-07-05 round 1: a bare selectbox "read as a dropdown-first interaction, not a search box,"
which is why round 2 built the text_input + selectbox combo this pass just removed) — flagged that
history to Guilherme directly rather than silently reverting it. Two things differ from round 1,
not just a straight revert: today's complaint was specifically about live-as-you-type behaviour,
which round 1 never had either (it was live-filtering but that wasn't the feedback that killed it);
and — the actual fix, confirmed with Guilherme via a direct question — every search box now starts
**blank** (`index=None`, placeholder text) instead of pre-filled with an already-selected player,
which round 1 always was. A pre-filled box reading as "a dropdown with a choice already made" is
plausibly a bigger part of the original "doesn't feel like a search box" complaint than the
click-to-focus mechanic itself, which is unavoidable with any combobox-shaped widget. Player
explorer's "About & Roadmap" copy and its own "How to use" steps updated to match (no more "press
Enter"). Leaderboard's name filter (feeds a multi-row table, not a single pick — no selectbox
pattern applies) kept as `text_input` but its placeholder now says "then press Enter" instead of
implying a live filter it can't deliver.

**Percentile direction bug.** Every percentile display in the app (signature stat cards, "All
per-90 stats" chart/table, Compare players table) computed `rank(pct=True)` directly on raw per-90
rates — correct for ten of eleven stats, backwards for the one where a *smaller* number is better:
a goalkeeper's `goals_conceded_p90`. A leaky keeper landed at the 90th+ percentile, reading as
"elite" next to every other percentile in the app. New `similarity.goodness_percentiles`
(+`LOWER_IS_BETTER_STATS`) flips just that column so every percentile means the same thing before
it's ever displayed — full account in ML_LEARNING_LOG.md. Also addressed the broader "percentile
alone doesn't convey good/bad" complaint: added `percentile_tier` (Elite/Very good/Good/Average/
Below average/Poor — the FBref/StatsBomb scouting-report convention) next to every percentile
number, everywhere one is shown. Found and fixed a smaller, pre-existing bug along the way while
touching every one of these format strings: percentiles read "91th" instead of "91st" (no ordinal
suffix logic) — new `format_percentile` helper fixes this app-wide.

**Style archetype rework.** Headline sentence dropped its inline "(+1.4σ)" parentheticals — "this
cluster does noticeably more X and less Y" now reads as plain English, with the exact z-scores one
click away in a new collapsed expander (mirrors the "All per-90 stats" expander's own progressive-
disclosure pattern, fixing the second complaint that the panel was "boring" — it no longer renders
a second full-height bar chart immediately under the first one). Inside that expander, bars are now
labelled "Much more (+1.4σ)" / "Typical (+0.1σ)" / "Somewhat less (-0.4σ)" via new
`style_intensity_label`, not a bare number — word first, Greek letter kept but demoted to a
secondary detail. Rounds before thresholding (not after) so two bars that display the same rounded
value never get different words.

**Verification.** Full `pytest` suite green (**89** — 86 unchanged + 3 new
`goodness_percentiles` cases in `test_similarity.py`). Playwright-over-Edge against a freshly
restarted local server (killed and relaunched twice mid-session to pick up on-disk changes, per
ML_TOOLING.md's "a page reload doesn't guarantee the server has the new code" lesson) confirmed:
live substring filtering with no Enter (typed "mess" → Messi appeared instantly at the top of the
dropdown); Player explorer and both Compare players pickers all start blank; the reworked Style
archetype panel renders plain-language labels with no visual duplication of the percentile chart
below it; percentile displays show tier words and correct ordinal suffixes (e.g. "91st (Very
good)"); a goalkeeper-relevant lower-is-better stat now reads consistently with every other stat.

**Docs updated:** PRODUCT_SPEC.md (this entry's search-box history cross-reference — full detail
lives here, not duplicated there), ML_LEARNING_LOG.md (the percentile-direction lesson, Module B).

---

## 2026-07-14 (cont. 2) — Scouting-report blurb + phase-alignment check-in

Two things this pass. First, a strategic check-in Guilherme raised directly: after several
sessions in a row inside Phase 8/9 (product/UX work), are Phases 5–7 (the core ML-depth phases —
xG uncertainty, Module B metric upgrades, 360-context xG) being quietly forgotten? Answered
honestly: yes, that's a real drift worth naming, not a false alarm — the Phase 8 order-jump on
2026-07-04 had a real deadline (a friend demo) that's since been satisfied, so continuing in Phase
9 no longer has that same justification. Recommended pivoting to Phase 5a (uncertainty on
goals−xG) next session. Before that, asked to rank the two open Phase 9 backlog items (the
Leaderboard filter question, the "new app features" candidates) by effort and do the fastest one
first — the **auto-generated scouting-report blurb** (reuses already-computed data, no new
modelling), clearly faster than a deep-link feature, a new team-level view, or the Leaderboard
filter's unresolved design question.

**Scouting-report blurb.** New `app.py` function `build_scouting_blurb` stitches three
already-rendered panels into one paragraph at the top of a player's page (new "Scouting report"
subheader, right after the page header): the Style archetype read (top 2 cluster traits + the
weakest one), the single best percentile stat (`percentiles.idxmax()`, using the same
goodness-adjusted percentiles and `percentile_tier` wording the rest of the page already uses),
and market value. A fixed template over already-verified numbers, not an LLM-generated summary —
it literally cannot say anything the rest of the page doesn't already say, since every value comes
from a computation that panel below it also uses. Required moving three existing computations
(`percentiles`, the cluster/`profile_clusters` read, the market-value lookup) earlier in the script
so the blurb has what it needs before its own panels render further down — reused, not duplicated;
the Style archetype and signature-stat sections below now read from the same already-computed
variables instead of recomputing them.

**Verification.** Full `pytest` suite green (**89**, unchanged — this is presentation-only, no
`src/` logic touched beyond the reordering, which changes nothing about what's computed). Playwright
-over-Edge confirmed the blurb reads sensibly for two different feature sets: a forward (Messi —
"A Key Passes and Progressive Passes forward, light on Clearances... Stands out most for Dribbles
Completed, ranking in the 100th percentile (Elite)... Valued at €120.0M") and a goalkeeper (Kasper
Schmeichel — confirms `goodness_percentiles`' goals-conceded flip doesn't surface a misleadingly
"good"-sounding stat via `idxmax()`). One honest nuance noted, not fixed: `idxmax()` can surface a
volume/context stat (e.g. a keeper's Shots Faced) as "stands out most for," which isn't really a
skill judgment the way Save % would be — inherited from the existing feature-set design (only
Goals Conceded is flagged direction-sensitive), not a new bug, and the same ambiguity already
exists in the percentile chart the blurb reads from.

**Docs updated:** ROADMAP.md (Phase 9 candidate list — scouting blurb marked done).

---

## 2026-07-14 (cont. 3) — Leaderboard "None" cell bug, round 2: Goals/Non-pen goals/Assists

Guilherme, driving the live app himself: "player leaderboards still has multiple missing/(empty)
values." The 2026-07-13 fix (see the archived entry, and CLAUDE.md's Current Status) only converted
xG/G-xG/Market value to hand-formatted text columns — Goals, Non-pen goals, and Assists were left on
`column_config.NumberColumn(format="%d")`. Those three are genuinely `NaN` for all 124 goalkeepers
(outfield feature set doesn't cover them — documented, intentional), so every goalkeeper row hit the
exact same Streamlit issue #7360 (`NumberColumn` renders a missing numeric cell as the literal text
"None") the prior fix was written to kill. Confirmed via `player_per90.parquet`
(`goals`/`non_penalty_goals`/`assists` all null for the 124-row Goalkeeper group, 0 nulls elsewhere)
before touching code.

**Fix:** same pattern as the 2026-07-13 fix, applied to the three remaining columns —
`render_leaderboard` now hand-formats Goals/Non-pen goals/Assists to text (blank string for NaN,
`f"{v:.0f}"` otherwise) *after* the Goals sort already ran on the numeric column, and their
`column_config` entries switched from `NumberColumn` to `TextColumn`. Extended the existing
"known trade-off" comment (lexical, not numeric, click-to-sort) to cover all six now-text columns,
not just xG/G-xG.

**Verification.** Full `pytest` suite still green (89, unchanged — display-only). Killed and
restarted the local Streamlit server (on-disk change, per the standing "reload isn't enough"
lesson), then Playwright-over-Edge: filtered the Leaderboard's in-page position filter down to
Goalkeeper-only (124 rows, where every one of these three columns is null) and screenshotted the
result — genuinely blank cells, no "None" text anywhere in the grid.

**Docs:** none beyond this entry — no new gotcha class, just the same fix applied to columns the
first pass missed.

---

## 2026-09-30 — Repo health check after a 2.5-month gap

First session since 2026-07-14. Committed and pushed the leftover Leaderboard fix (`9d000ea`,
CI green), then ran a full health check: every doc read, code reviewed, notebooks re-executed
against current `src/`, CI annotations, the live app, and upstream sources (StatsBomb, Streamlit,
Python EOL). Nothing was fixed in code this pass. Findings, most important first:

- **Streamlit #7360 was already fixed upstream.** `st.dataframe(placeholder="")` exists in the
  installed 1.58, so the six-column text workaround (and its lexical click-sort) can go. See
  ML_TOOLING.md's correction.
- **README's 8 images have never been committed** (`outputs/*` is gitignored), so they render
  broken on GitHub.
- **README/notebook 03's Module B story is stale** since clearances/blocks were added on
  2026-07-05: cluster members, neighbour lists, and the Antonio one-man cluster (now gone). See
  ML_LEARNING_LOG.md. Notebooks 02/03 re-run clean. 01 fails only on the SSL issue below.
- **Python HTTPS is down on this machine** (Avast rotated its root cert). This blocks StatsBomb
  pulls, pip, and notebook 01. The original 2026-06-28 fix had been lost from ML_TOOLING.md;
  recovered there, with a durable fix.
- **Deadlines:** Python 3.10 reaches EOL on 2026-10-31. `ubuntu-latest` moves to Ubuntu 26 on
  2026-10-19. CI warns that `actions/checkout@v4`/`setup-python@v5` target deprecated Node 20. The
  "3.10 → newer" Phase 9 item now has a date on it.
- **Scope facts recovered or changed:** no FIFA World Cup 2026 in StatsBomb open data (the Phase 9
  "current tournament" model is moot as framed). Women's EURO 2025 is published with 360.
  StatsBomb also has Women's World Cup 2023 (360), Liga F/Serie A Women 2023/24, NWSL 2023 and
  MLS 2023 (360), none used here. 360 data exists for WC 2022/AFCON 2023/EURO 2020 too, not only
  Leverkusen/EURO 2024 as Phase 7 assumes, but **zero 360 frames are cached** (Phase 7's "should
  already be pulled" is wrong). `config.SETS_WITH_360` also skips WC 2022/AFCON 2023.
- **Unused cached data with a product use:** 16 Barcelona seasons of shots (2004/05–2020/21) plus
  La Liga/Serie A/Ligue 1 2015/16 shots are already extracted. Scoring them with the fitted model
  would give most of the similarity pool a Finishing panel, and a Messi-era per-season goals−xG
  "career" view. Neither needs new pulls, unlike the per-90 career idea.
- **Lost decision:** the 2026-07-14 (cont. 2) recommendation to pivot to Phase 5a (goals−xG
  uncertainty) never reached CLAUDE.md's "Next session" note.
- **Doc drift:** CLAUDE.md (test count 86 vs 89, scouting blurb still listed as open), FRAMEWORK.md
  (the README's "New here?" doc still says the app is "planned"), PRODUCT_SPEC.md (4 of 8 `#L`
  anchors wrong, v1 mockup still shows Leverkusen/"GKs excluded"), ARCHITECTURE.md (`app.py`
  missing from the import graph, "future" app), ROADMAP.md (Phase 7 checklist still says GitHub
  Desktop), PITCH.md (86 tests), and `config.py`'s SIMILARITY_SETS comment (says there is no
  cross-league normalisation yet). This file also had the 2026-07-14 (cont.) entry duplicated
  verbatim in PROGRESS_ARCHIVE.md; removed here.
- **Structure:** `app.py` is 1,406 lines. The Player explorer (~490 lines) is top-level script code
  while the other three views are functions, and its pure helpers have zero tests (the `AppTest`
  smoke runs were never committed). `plotly`/`seaborn` are unused. The app installs
  `jupyter`/`pytest` on Streamlit Cloud. `statsbombpy`/`kloppy` are import-time dependencies of the
  app via `similarity → data_loader`. The 8.2 GB `data/cache` lives inside OneDrive (DATA.md says
  ~1–2 GB).

**Docs updated:** ML_TOOLING.md (#7360 correction + the recovered/updated Avast certificate
entry), ML_LEARNING_LOG.md (feature change → stale qualitative claims), this file.

---

## 2026-10-01 — Executing the health-check plan, one commit per phase

Guilherme approved the 2026-09-30 plan. Every health-check item gets fixed before any further
model work. He asked for one commit + push per item, and for a "pin" on expanding data ingestion
(Kaggle and other sources) and on using 360. The order was changed to put HTTPS first, because it
unblocks pip and every data pull. Phases:
(1) HTTPS + ingestion resilience, (2) quick wins, (3) `app.py` restructure + tests,
(4) Python 3.12 readiness, (5) ingestion: women's tournaments + the data/360 pin, (6) docs
restructure.

**Phase 1: HTTPS + ingestion resilience.**
- *Fixed the machine:* upgraded pip 22.2.2 → 26.2.1, bootstrapped with a throwaway CA bundle. It
  now verifies against the Windows store by default. Also installed `truststore` 0.10.4.
- *Fixed the project:* new `src/net.py`.
  - `use_os_trust_store()` (`truststore.inject_into_ssl()`, a no-op when `truststore` is absent)
    runs at `data_loader` import and before the Transfermarkt download.
  - `with_retries()` retries 429/5xx/dropped connections with exponential backoff and honours
    `Retry-After`. A 429 starts at 30s, a dropped connection at 2s. A 404 or a certificate error
    fails fast.
  - Every StatsBomb fetch (`_disk_cached`, `load_competitions`, `load_matches`) and the
    Transfermarkt download go through both.
- *Tests:* `tests/test_net.py` (11 tests, offline, injected `sleep`) caught a real bug while being
  written. `urllib.error.HTTPError` proxies unknown attributes to its response file, so
  `getattr(exc, "response", None)` raised `KeyError` instead of returning `None`; it's now
  type-checked first.
- *Verified live:* `load_competitions()` (80 competitions), `load_matches` for Women's EURO 2025
  (31 matches), and a Transfermarkt GET all work from Python again. Notebook 01 re-executes clean
  (it had failed on SSL yesterday). Full suite: 100 passed.
- *Docs:* ML_TOOLING.md (the applied fix), ARCHITECTURE.md + CLAUDE.md layout (`net.py`). Also
  archived the two 2026-07-14 entries to keep this file short.

**Phase 2: quick wins.**
- *2a, Leaderboard back to numeric columns:* `placeholder=""` replaces the six hand-formatted
  text columns, so click-to-sort is numeric again (verified in Edge: "Non-pen goals" descending
  reads 37, 33, 31, 29 …). Goalkeeper rows stay blank rather than "None". Market value is now a
  numeric € millions column. Side finding while checking the output: **Luis Suárez (Barcelona) has
  no market value.** Transfermarkt has two "Luis Suárez" profiles with the same position (born
  1987 and born 1997), so the matcher correctly leaves him unmatched. But DATA.md claims he was
  one of the spot-checked stars that resolved. That claim is fixed in the docs phase, and a
  birth-date/club tiebreak goes to the backlog.
- *2b, README images:* the full pipeline re-run (89s, from cache) left `metrics.json` and
  `data/manifest.json` **byte-identical**, so the rebuild is still reproducible after 2.5 months.
  Its 9 PNGs (~3.1 MB, the EURO 2024 shot map alone is 2.1 MB) are now committed through a
  `!outputs/*.png` exception in `.gitignore`. README's 8 embedded charts render on GitHub for the
  first time.
- *2c, Module B narrative:* recomputed notebook 03's clustering with the current 11 features and
  rewrote every stale claim to match. That covered README's cluster examples and neighbour table
  (its "all five lists" was also wrong: the table has three rows), MODULES.md's
  "validated against" line, ROADMAP 6c, and two `src/` docstrings that still called Antonio a
  mislabelled winger. Notebook 03 was re-executed in place and its outputs now match
  `metrics.json` (0.223/0.256/0.244). The most interesting finding: **Antonio is still the most
  extreme defender** (nearest neighbour 6.3 standardised units away, 2–3× typical), but K-means
  now spends its fourth defender cluster on a real archetype, ball-playing centre-backs
  (Alderweireld, van Dijk, Koscielny), and absorbs him into the attacking full-backs as their
  farthest member. A hard cluster label can hide an outlier as easily as reveal one (logged in
  ML_LEARNING_LOG.md).
- *2d/2e, CI + deps housekeeping:* `actions/checkout@v7` + `actions/setup-python@v7` (both Node
  24; CI had warned that v4/v5 target the deprecated Node 20). `runs-on` pinned to `ubuntu-24.04`,
  because `ubuntu-latest` moves to Ubuntu 26 on 2026-10-19 and this job still tests Python 3.10.
  Dropped the unused `plotly`. `seaborn` stays pinned: nothing here imports it, but `mplsoccer`
  depends on it, so the pin keeps a future release from breaking the plots. The fuller
  requirements split (app runtime vs. dev) is Phase 4.

**Phase 3: `app.py` restructure + tests.**
- Pure presentation helpers moved to a new `src/presentation.py`: `percentile_tier`,
  `format_percentile`, `style_intensity_label`, `build_scouting_blurb`, `format_market_value`,
  `lookup_market_value`, `STAT_LABELS`, `SIGNATURE_STATS_BY_POSITION`. There is also a new
  `feature_columns_for(position_group)` that replaces two copies of the goalkeeper-vs-outfield
  branching.
- The Player explorer was ~430 lines of top-level script; it is now `render_player_explorer()`,
  like the other three views.
- Dated history narration in comments was trimmed to the "why" (the 18-line search-box saga is
  now 5 lines pointing at PRODUCT_SPEC.md). `app.py` went from 1,406 to ~1,190 lines.
- New `tests/test_presentation.py` (34 cases) and `tests/test_app_smoke.py` (9 `AppTest` runs:
  every view, an outfield player in and outside the xG set, a goalkeeper, the row-click jump,
  same- and cross-position Compare). These are the checks earlier sessions ran by hand and never
  committed. Full suite: 143 passed.
- *A test caught a markup bug:* `build_scouting_blurb` wrapped already-bolded traits in another
  `**…**`. It turned out to be invisible, because Streamlit's renderer nests the `<strong>` tags
  (checked in Edge), but it relied on renderer leniency. Fixed; each trait is now bold on its own,
  like the Style archetype sentence.
- Verified in a real browser after a clean server restart: Harry Kane's full page renders the
  same as before (blurb, stats, archetype, radar, neighbours, Finishing 25 / 20.8 / +4.2, shot
  map).
- *Docs:* ARCHITECTURE.md import graph. It had also drifted: `app.py` was missing entirely, and
  `config`/`models`/`pipeline`/`similarity` didn't list `app_data.py` as a consumer. Also the
  CLAUDE.md layout, and the ROADMAP.md pointer to the blurb.

**Phase 4: Python 3.12 readiness.**
- *The app no longer needs the ingestion libraries.* `data_loader` imports `statsbombpy`/`kloppy`
  lazily (`_statsbomb()`), so importing `similarity` (and through it `app.py`) loads neither.
- *Requirements split.* `requirements.txt` is now the app's runtime only: streamlit, pandas,
  numpy, scikit-learn, matplotlib, mplsoccer, seaborn, pyarrow. That's what Streamlit Cloud
  installs; it no longer pulls jupyter/pytest/statsbombpy/kloppy. `requirements-dev.txt`
  (`-r requirements.txt` + ingestion, truststore, jupyter, pytest) is for development.
- *Verified on 3.12 before touching CI.* Two isolated `uv` envs on CPython 3.12.14, short path
  under `%TEMP%`, deleted afterwards:
  - runtime-only + pytest: full suite **143 passed**, with statsbombpy/kloppy not even installed;
  - full dev env: installs cleanly, `load_competitions()` works through `truststore`, and a
    pickled events cache written by 3.10 reads fine on 3.12.

  The same pins work on both versions; no version bumps were needed.
- *CI:* the `pytest` job is now a 3.10/3.12 matrix on `requirements-dev.txt`. A new
  `app-runtime` job installs only `requirements.txt` on 3.12 and runs the app smoke tests, which
  catches the app depending on a dev-only package before the live deployment does.
- *Left for Guilherme,* both in ROADMAP.md's Phase 9 item: redeploy the Cloud app on 3.12
  (delete + redeploy, same subdomain) and switch the local interpreter. Then drop 3.10 from CI.
- *Docs:* README "Running it", CLAUDE.md layout, ROADMAP.md, ML_TOOLING.md (a venv under the
  ~180-character scratchpad path fails with `0xc0000106` = STATUS_NAME_TOO_LONG; uv needs
  `UV_SYSTEM_CERTS=1` behind Avast).
- *A loose end from 2b:* notebooks 02/03 also `savefig`'d the same eight PNGs the pipeline writes.
  Re-running notebook 03 (item 2c) rewrote `player_radar_examples.png` with slightly different
  bytes, which would have caused committed-file churn depending on which ran last. The notebooks
  now display their figures inline only. A comment names `python -m src.pipeline` as the one
  producer. Both were re-executed (0 errors) and `outputs/` stayed untouched.

**Phase 5: ingestion.**
- *5a, latent stale-cache bug fixed first:* `pipeline.py`'s three shot-table caches were keyed only
  on "the file exists". So adding a tournament to `GENERALISATION_TEST_SETS` would have silently
  reused the old table, and the new tournament would never have reached `metrics.json`. New
  `_cache_matches_datasets` compares the cached `competition_id`s with the config list and
  rebuilds on any mismatch. Two new tests cover the cases: a config that gained a tournament, and
  a legacy cache with no competition ids.
- *5b, women's tournaments pulled and scored:* new `Dataset.gender` field, plus
  `WOMENS_WORLD_CUP_2023`. Both women's tournaments are in `GENERALISATION_TEST_SETS`. The new
  staleness check rebuilt the table on its own; there was no 429 this time. 7,215 held-out shots
  across 6 tournaments.
  - ROC-AUC: WWC 2023 **0.777**, Women's EURO 2025 **0.763**, inside the men's 0.763–0.808 band.
  - Goals ÷ xG: 0.98 and 0.83, so no women's-specific under-prediction. The Women's EURO Brier
    (0.092, worst) reflects its higher base goal rate (logged in ML_LEARNING_LOG.md).
  - **Correction:** "EURO 2024 is the floor" had been false since July, because Copa América's
    0.763 is lower. Fixed in README, MODULES, PITCH, CLAUDE.md and the app's copy (whose
    hardcoded "4 tournaments" now reads from `metrics.json`).
  - The headline 0.765 and `metrics.json`'s `xg` block are unchanged.
- *5c, a non-deterministic PNG:* `euro2024_shot_map.png` changed on every pipeline run. mplsoccer
  paints the "grass" pitch from the *global* `np.random`. `plot_shot_map` now seeds just that draw
  and restores the caller's RNG state. Two runs now give identical hashes, and
  `tests/test_visualisation.py` guards both properties.
- *5d, the pin* (ROADMAP.md Phase 4e):
  - New StatsBomb leagues checked: Liga F, Serie A Women and NWSL are full seasons; MLS 2023 is
    Inter Miami only (6 matches).
  - 360 probe on one match: 100% of shots have a freeze frame, 2.7 MB/match, ~800 MB for all six
    360 datasets. `config.SETS_WITH_360` now derives from a new `ALL_DATASETS` (it used to skip
    WC 2022/AFCON).
  - External sources ranked: Understat, then the Wyscout public set, then PFF WC 2022 tracking.
  - Two more backlog items in Phase 9: the Suárez market-value tiebreak (DATA.md's
    spot-check claim was false), and the live demo sleeping.

**2026-10-02 follow-ups (Guilherme's requests, Phase 6 paused):**
- *Local Python → 3.12.10:* installed per-user via winget, first on the user PATH (3.10 kept as a
  rollback). Dev requirements installed, `fap312` Jupyter kernel registered, and
  `.vscode/settings.json` points at it. Full suite on 3.12: 147 passed. A full `python -m
  src.pipeline` on 3.12 reproduced `metrics.json`, `data/manifest.json` and all 9 PNGs
  **byte-for-byte**, so changing the interpreter changed no number and no pixel.
- *Streamlit Cloud → 3.12: not done, needs Guilherme's account.* The Python version can't be
  changed on a deployed app; it has to be deleted and redeployed. Exact steps are in ROADMAP.md's
  Python item.
- *World Cup 2026:* still not in StatsBomb open data (newest update 2026-05-26). A CC0 dataset
  (mominullptr) has all 104 matches with lineups and match-level xG, but no shot coordinates.
  It's usable for a team-level model only. Logged in ROADMAP.md's Phase 9 WC item.
- *LinkedIn post → paolomagni/football-platform* (GCP Cloud Run → BigQuery → dbt → Looker,
  Terraform, OIDC CI) logged as a future data-engineering showcase idea in ROADMAP.md Phase 9.

**Phase 6: repo + docs restructure** (resumed the same day).
- *6a, root declutter* (Guilherme felt "overwhelmed" opening the repo). `.vscode/settings.json`
  is untracked and `.vscode/`/`.claude/` are gitignored: per-machine absolute paths have no place
  in a public repo, and the local copy still works. Removed the `Makefile` (redundant with
  `python -m src.pipeline`, and `make` isn't on Windows) and `.claudeignore` (duplicated
  `.gitignore`). `conftest.py` moved into `tests/`, and `ML_LEARNING_LOG.md` into `docs/`, with the
  pre-commit hook, the CI check and every link updated. The root now holds only README, CLAUDE.md,
  app.py, metrics.json, the two requirements files, and the folders.
- *6b, one roadmap file:* `docs/INITIATIVE.md` (phase table + milestone index) is merged into
  `docs/ROADMAP.md`, ahead of the per-phase task lists. Two files had been describing the same
  phases. The original S1–S9 session table moved to PROGRESS_ARCHIVE.md, where it stops looking
  like a second, conflicting 0–9 numbering. Every link was repointed, including the app's About
  page.
- *6c, PRODUCT_SPEC.md rewritten as the spec of the app that exists* (458 → ~180 lines). It
  covers the four views, a component→backend map by function name (4 of the 8 old `#L` anchors
  were wrong), data flow/runtime and the tech choice. It keeps a **UX decision log** (search box
  rounds 1–3, blanks via `placeholder`, percentile direction + tier words, drill-down key scoping,
  …) so a rejected design isn't silently reintroduced, plus a known-gaps list. The dated build
  logs it used to carry were already duplicated in PROGRESS/ARCHIVE. FRAMEWORK.md's "Product
  Layer (Planned)", ARCHITECTURE.md's "future app" and ROADMAP Phase 8's "scoped to PL 2015/16"
  were updated to match.
- *6d, entry-point docs:*
  - CLAUDE.md went from 218 to 154 lines. Its ~70-line "Current Status" run-on paragraph is now ~25
    lines with an explicit "next session" list. The layout block had duplicate ROADMAP lines after
    the merge. The git rule now matches Guilherme's preference: "commit" includes push, one commit
    per plan item.
  - README's repository tree is down to the top level, plus a docs map table. A reader was being
    sent to CLAUDE.md (assistant instructions) for the doc index. "What's next" was refreshed.
  - PITCH.md: 7,215 held-out shots across 6 tournaments; the test count is no longer pinned to a
    stale exact number.
- *6e, ROADMAP Phase 9 regrouped:* open items are grouped as app/product, models/data and
  infrastructure, and done items are one-liners. The "bigger visual + docs pass" flagged on
  2026-07-13 is closed by this whole effort. The "player career" item now records that an **xG
  career is buildable from already-cached Barcelona shots**, with no new pulls.

---

## 2026-09-30 → 10-02 — Health check after a 2.5-month gap, then a six-phase fix-up

Full detail (every finding, number and bug) is in [PROGRESS_ARCHIVE.md](PROGRESS_ARCHIVE.md)
under the same dates. One commit + push per item, CI green throughout.

- **Health check (09-30).** Read every doc and reviewed the code; re-ran the notebooks and checked
  CI, the live app and the upstream sources. Results were logged before any fix.
- **Phase 1, HTTPS + ingestion.** Avast rotated its root cert, so Python HTTPS was dead. New
  `src/net.py` routes downloads through the OS trust store (`truststore`) and adds
  retry/backoff. pip was upgraded (22 → 26). The lost certifi gotcha was recovered into
  ML_TOOLING.md.
- **Phase 2, quick wins.**
  - The Leaderboard is numeric again via `st.dataframe(placeholder="")`; Streamlit #7360 had been
    fixed upstream since 2025-11.
  - README images were committed; they had been broken on GitHub because `outputs/` was ignored.
  - The Module B narrative was rewritten for the 11-feature clusters. The Antonio one-man cluster
    no longer exists, but he's still the most extreme defender.
  - CI actions bumped to v7; plotly dropped.
- **Phase 3, `app.py`.** Text helpers moved to `src/presentation.py`, the Player explorer became a
  function, and `tests/test_presentation.py` + `tests/test_app_smoke.py` (AppTest) were added. A
  nested-bold blurb bug was caught along the way.
- **Phase 4, Python 3.12.** Requirements split into runtime vs. dev; statsbombpy/kloppy are now
  lazy-imported. CI runs a 3.10/3.12 matrix plus an `app-runtime` job. The local interpreter is
  3.12.10 (10-02), and the pipeline reproduces byte-for-byte on 3.12. *The Streamlit Cloud
  redeploy on 3.12 is still open* (approved by Guilherme, next session).
- **Phase 5, ingestion.**
  - A stale-cache bug was fixed (caches now check competition ids).
  - Women's EURO 2025 + Women's World Cup 2023 were wired in (0.763 / 0.777, no women's
    under-prediction).
  - "EURO 2024 is the floor" was corrected: it was false, because Copa América is lower.
  - The shot map was made deterministic (mplsoccer's grass texture used the global RNG).
  - Phase 4e (new sources + 360) was pinned.
- **Phase 6, declutter + docs.** `.vscode` untracked; Makefile and .claudeignore removed;
  conftest/ML_LEARNING_LOG moved; INITIATIVE merged into ROADMAP; PRODUCT_SPEC rewritten as the
  app's spec (458 → 168 lines); CLAUDE.md slimmed (218 → 154 lines); README docs map added; Phase
  9 regrouped.
- **Also logged:** World Cup 2026 is not in StatsBomb open data yet; the CC0 match-level dataset
  has no shot coordinates. paolomagni/football-platform is noted as a DE-showcase reference. The
  Luis Suárez market-value tiebreak and the sleeping live demo went to the backlog.

**Next:** (1) redeploy the Cloud app on Python 3.12, then drop 3.10 from CI; (2) Phase 5a,
uncertainty on goals − xG.

---

## 2026-10-02 (cont.) — Re-audit of the health check

Guilherme asked for a last check for loose ends before moving on. Every 2026-09-30 finding was
re-verified against the repo.
- **Closed, verified:** every item except the Cloud redeploy on 3.12, which is still pending and
  comes next. Full suite 147 passed. Every relative link and `#L` anchor resolves except two in the
  archive (below). README PNGs are tracked; CI is on actions v7 + `ubuntu-24.04`; the requirements
  split is in place. The Suárez correction is in DATA.md. `app_data/` rebuilt on 3.12 gives
  identical frames, so the committed 3.10 files were kept (diff ≤ 9e-16, see ML_LEARNING_LOG.md).
- **Killed:** a leftover `streamlit run` (port 8599, Python 3.10, `0.0.0.0`) from the 10-01
  browser check had been running for a day. No local Streamlit process is left (ML_TOOLING.md).
- **New, logged in ML_TOOLING.md:** this VS Code session still resolved `python` to 3.10.7, because
  it predates the PATH change (fix: restart VS Code). A form-feed byte had corrupted a path in
  ML_TOOLING.md's uv entry; it is repaired and the way it happened is noted.
- **New, logged as ROADMAP.md Phase 9 "Re-audit fixes":**
  - the similarity-table cache only checks that the file exists (latent; no number is wrong today);
  - the doc-lint covers 9 xG numbers, not the per-tournament AUCs or the silhouettes;
  - `src.app_data` takes ~10.6 min, re-reads events twice per competition, and isn't part of
    the pipeline;
  - three restructure leftovers (Makefile/INITIATIVE mentions, two dead archive links);
  - a list of the docs that need updating once the redeploy happens.

**Fixed the same day** (Guilherme: fix rather than just log; one commit + push each):
- *Similarity cache:* `pipeline.build_similarity_table` now rebuilds when the cached columns differ
  from the new `similarity.PER90_TABLE_COLUMNS`, which is also what `build_player_per90_features`
  returns. The real pipeline run on 3.12 detected the stale July pickle and rebuilt it on its
  own. `metrics.json`, the manifest and all 9 PNGs came out byte-identical. +1 test.
- *Doc-lint:* now also requires the six per-tournament AUCs in README/CLAUDE/MODULES and the
  silhouette range ("0.22–0.26") in CLAUDE/MODULES/PITCH. A deliberately drifted AUC is caught.
- *Restructure leftovers:* two dead archive links and the "Makefile" in the phase table.
- *Notebooks on 3.12:* all three re-executed on the `fap312` kernel with 0 errors (01 in 74s, 02
  in 14s, 03 in 11s). Every printed result is unchanged; only warning paths differ. 03 ran on the
  rebuilt similarity pickle. The kernelspec stays the portable `python3`.
- *Deferred, then done in the next entry:* speeding up `src.app_data` (a real per-90 cache was
  rejected: it would bring back the stale-cache risk).

**Next:** (1) restart VS Code, then redeploy the Cloud app on 3.12 and do its CI/doc pass;
(2) Phase 5a.

---

## 2026-10-02 (cont. 2) — Closing the open items

Guilherme asked to close every open item (asking where needed). VS Code restarted, so both shells
now resolve `python` to 3.12.10.
- *Test crash found while doing it:* a subset of test files crashed with `0x80000003` (Tk backend
  plus AppTest threads). Present before any change; the full suite only passed by import-order
  luck. `tests/conftest.py` now forces Agg (ML_TOOLING.md). 152 passed.
- *Cache out of OneDrive:* new `FAP_CACHE_DIR` setting (`data_loader.resolve_cache_dir`; the default
  is still `data/cache`). The 4,378 files (8.5 GB) moved to a folder outside OneDrive in 1 s (same
  drive), and the variable is set for Guilherme's user account. The first cache miss in a run now
  prints where it downloads to, so a process that can't see the variable won't silently
  re-download gigabytes. +4 tests.
- *Faster app-data build:* `similarity.build_season_per90_tables` reads each match once for both
  the outfield and goalkeeper tables. With the cache outside OneDrive, `python -m src.app_data`
  went from 636 s to 191 s; all four tables are identical to the committed ones (to 1e-12) and no
  file was re-downloaded. +1 test (one pass, same output as the separate builders).

---

## 2026-10-02 → 10-03 — Deep audit: three shipped data bugs, then hardening

Guilherme wasn't confident two health checks had found everything and asked for a ground-up
audit until there's a clear green light. Every `src/` module, `app.py`, the tests, CI, configs and
docs were read, and each suspicion was checked against real data before acting.

**Wrong data the live app was showing (fixed, with tests that read the shipped tables):**
- *Goalkeeper save %:* median 38% instead of ~70%. StatsBomb's "Shot Faced" is only the remainder
  (off target/blocked), not all shots. Shots faced, saves (incl. penalty saves), goals conceded
  (incl. penalties) and save % are now counted correctly, verified on 150 matches. Shots faced
  became display-only (it measures the defence), like outfield `goals`.
- *Ligue 1 had 21 teams:* "Marseille"/"Olympique de Marseille" and "Caen"/"Stade Malherbe Caen"
  split players' seasons (Mandanda appeared twice). Team names are now mapped onto each match
  sheet; the pool grew from 1,635 to 1,638 players, and from 124 to 123 keepers.
- *Market value attached to the wrong people:* Dani Alves, Koke, Gabi, Danilo, Fernandinho, Jonny
  Evans, David Silva (€100k from a 2024 valuation) and more. A club check now requires
  Transfermarkt to place the player at the StatsBomb team's club within 12 months of the season:
  76 of 1,244 matches removed, 1,168 kept (~87%), all stars still correct.

**Also fixed:**
- *"Key Passes" label:* StatsBomb flags a pass that set up a goal as an assist and never also as
  a shot assist (0 overlaps in 120 matches), so the count excludes assists (Özil: 123 + 19). The
  feature stays as is: disjoint is cleaner for clustering. The label now reads "Key Passes (excl.
  Assists)" in the app and on the radar; only `player_radar_examples.png` changed.
- A page crash when fewer than three radar axes were selected. Goals Conceded is now drawn
  reversed on the radar.
- Cache writes are atomic (`net.write_atomically`). The manifest now pins the six similarity
  leagues too: 13 datasets, 2,109 matches.
- The game-state feature walks events in StatsBomb's own order; no shot was affected.
- Doc-lint now also checks the app numbers (players, keepers, market values, match rate) against
  `app_data/`.
- Removed dead config (`PHASE_4_*` lists) and a dead tuple branch; one home for `CLUSTER_K` and
  the outfield group list; shared GBM settings; corrected docstrings (CV "random slices",
  `--force` "re-pull", "offline" builds) and six app statements wrongly saying Leverkusen
  players have xG.
- Checked and left alone: CV scheme (mean 0.783 under every scheme, logged), dependency audit (no
  known vulnerabilities), statsbombpy row order (no impact).

**Verified:** 170 tests pass. The pipeline run gives `metrics.json` and all 9 PNGs byte-identical
(25 s now). `app_data/` was rebuilt with the fixes, and the notebooks re-executed.

---

## 2026-10-03 — Live app moved to Python 3.14

Guilherme deleted the 3.10 app and redeployed. The new app crashed with `ModuleNotFoundError:
matplotlib`: its Python was the Cloud default, 3.14, and the pinned numpy 2.2.6 has no 3.14 wheel,
so nothing beyond Streamlit's own packages got installed (ML_TOOLING.md). Guilherme asked why not
just use 3.14. No reason not to: it's the Cloud default and supported until 2030.
- numpy 2.2.6 → 2.3.5, the only pin without 3.14 wheels. Every other runtime pin has them.
- Verified on 3.14.7 (local venv) and 3.12: 171 tests pass on both. The app's tests also pass
  with only `requirements.txt` installed, as on the Cloud. Pipeline outputs are identical across
  the two versions. `metrics.json` is unchanged, while `feature_importance.png` moved in the third
  decimal from the numpy bump (ML_LEARNING_LOG.md).
- CI matrix is now 3.12 (local) + 3.14 (Cloud), with the `app-runtime` job on 3.14. The runner stays
  pinned to `ubuntu-24.04`, so the image changes only on purpose. 3.10 references updated in the
  docs.

**Keepers: only shots on target count** (Guilherme's call). The "shots faced in total" figure next to
save % is gone. A save of a shot going wide ("Shot Saved Off Target") no longer counts as a save,
because StatsBomb's own shot outcome calls that shot off target: 166 saves across 90 keepers, at
most 5 each. Median save % 70.1% → 69.8%. Outfield data and market values are unchanged. 12 of 123
keepers moved archetype (soft continuum). Keeper silhouette 0.238 at K=2 (was 0.237), 0.187 at
K=4 (unchanged). The rebuilt xG tables differed only by float noise from the numpy bump, so the
committed files were kept.

**Market value: Luis Suárez and 158 more** (Guilherme asked "what's happening to Suárez?").
Transfermarkt has two "Luis Suárez" profiles, and the matcher dropped any name with two
candidates before the club check could tell them apart.
- StatsBomb's lineups carry each player's popular name (`player_nickname`: "Koke", "Dani Alves",
  "Luis Suárez"), which is how Transfermarkt names players. It now flows into the per-90 tables
  as `nickname`.
- Matching is now two plain steps. `find_name_candidates` lists every Transfermarkt player matching
  the nickname or the full name, exactly or by distinctive words. `keep_candidates_at_the_right_club`
  keeps the one valued at the player's club that season (no candidate or two left = blank).
  Letters like Ł/Đ/ð are transliterated the way Transfermarkt writes them. The position tiebreak
  changed nothing any more and was removed.
- 1,168 → **1,327 of 1,347 (~99%)**: no existing match changed, and all 159 new ones were reviewed by
  hand (Suárez €90M, Koke, Isco, Fàbregas, David Silva, Dani Alves, Pepe, Mikel...). 20 stay
  blank (spellings with no shared word, bare common names like "Nacho", parent-club loanees).
- The pipeline's similarity cache rebuilt itself for the new column. `metrics.json`, PNGs and the
  manifest are byte-identical, and per-90 values and clusters are unchanged.

**Phase 5a heads-up, measured:** the Finishing panel's in-sample xG vs. out-of-fold xG moves a PL
player's goals − xG by 0.02 goals on average (max 0.20); the top-10 overperformers are the same
set. 5a should still use out-of-fold xG (ML_LEARNING_LOG.md).

---

## 2026-10-03 (cont.) — Product rethink; three more women's leagues

Guilherme, after seeing the redeployed app: lots of numbers, no insights, cheap-looking UI,
jargon (σ, "Euclidean distance"), legal names, and no reason to block midfielder-vs-forward
comparisons. Agreed plan, in order:
1. **More data (done here).** Checked what exists before deciding: StatsBomb open data has no
   further full men's league seasons (Bundesliga 15/16 and Ligue 1 21/22–22/23 are one club's 34
   games each). It does have three unused full women's seasons. **Liga F 2023/24, Serie A Women
   2023/24 and NWSL 2023** are now in `SIMILARITY_SETS`: 9 competitions, **2,170 players** (168
   keepers), team counts checked in `test_app_data.py`. Download + rebuild took 17.5 min, and
   market values are unchanged. Keeper silhouette is now 0.214 at K=2 and 0.198 at K=4 (outfield
   0.133–0.141 at K=4). Larger men's expansion = Wyscout 2017/18 (Phase 4e), and Kaggle's "all
   World Cups" sets are results-only (already noted in ROADMAP 4e on 10-01).
2. **Redesign** (next): Streamlit kept. A mockup (Home with findings, a three-question player
   page, Compare with a verdict) was approved as the direction. Lookalikes come in separate men's
   and women's top-5 lists, both ways. The short version and verdict sentences will be generated
   by tested rules, not an LLM.
3. Wyscout 2017/18, then Phase 5a.

---

## 2026-10-06 — Redesign step 1a: the rule-based text

Guilherme approved the plan, plus the league-adjusted ranking below ("go ahead, log all that").
- **`src/narrative.py` (new).** The player page's short version: standout stats, then finishing
  (or saves), then price. Without a price (women's football, unmatched men) the closest match in
  each game takes the last slot. Compare's verdict: closeness rank, each side's leads, keepers'
  save %, then the price gap. Every threshold is a named constant calibrated on the real pool.
- **`similarity.py`:** `rank_matches` is the full ranking (`find_similar_players` is now its top n,
  output unchanged). `league_adjusted_percentiles` is the new basis for "top N%".
  `pair_closeness` is Compare's rank, in the right space for each position pair. Also
  `config.GENDER_BY_COMPETITION`, `presentation.ordinal` and `presentation.popular_name`.
- **Decisions, each measured first** (ML_LEARNING_LOG.md has the numbers):
  - Percentiles rank league standing, not raw rates (a ~6-point mean shift, up to ~50).
  - Finishing is quoted as exact odds for an average finisher ("about one season in 22").
  - Closeness is a rank, not a distance cutoff.
  - Mixed-position pairs get their own space, because `_lz` is position-relative.
  - A lead needs both a league-SD gap and a visible raw gap.
- **Checked on 16 players and 8 pairs:**
  - Mahrez reads almost word for word like the mockup.
  - Benzema–Pajor: "closest match among 194 women's forwards".
  - Also checked: keepers, women, players with no xG, Kanté ("too few chances to judge"), and a
    keeper against an outfielder (refused).
  - Reading the output changed three rules: leads must be visible in the raw numbers, all-below-
    median keepers are "quiet keepers", and women get the cross-game sentence.
- **Verified:** 233 tests pass, and the pipeline's `metrics.json`, PNGs and manifest are
  byte-identical. `app.py` is untouched, so the live app doesn't change until step 1b.
- **Open for 1b:**
  - 159 players have no nickname and a long legal name ("Mary Alexandra Earps", Liga F double
    surnames).
  - The page must say "similar style, not the same level" next to prices.

---

## 2026-10-10 — Redesign step 1b: the pages (in stages)

Stages, one commit + push each: **A** view models (done) · B Player page + top navigation + theme ·
C Compare · D Home, Leaderboard, How it works · E docs.
- **A. `src/profile.py`:** `prepare_pool` (adds each player's game, ranks every position group
  once), `build_player_profile` (strength/weakness bars, finishing or saves, price, men's and
  women's top-5 lookalikes, the short version) and `build_compare_view` (verdict + one row per
  stat). Pure functions, tested on the real tables (`tests/test_profile.py`); a profile builds in
  ~0.05 s.
- **A. `src/findings.py`:** the Home cards are computed, not typed (the mockup still said six
  leagues). Biggest over/under-performer against their chances (Agüero +6.5, Jerome −4.2), the
  share of valued men with a half-price top-3 lookalike (94% of 282 at €10M+; stated as a fact
  about the pool with its caveat, because "the biggest gap" picks Ronaldo vs. Bony), and the most
  valuable man whose closest woman has him as her closest man (Agüero ↔ Khadija Shaw, both Man
  City). `python -m src.findings` writes `app_data/findings.json` in ~16 s, and `src.app_data`
  calls it at the end of a rebuild.
- **B. The new shell, Home and Players pages.** `app.py` is now just the page frame and a top
  `st.navigation` (Home, Players, Compare, Leaderboard, How it works); each page is a script under
  `views/`. `views/components.py` holds the stylesheet (the mockup's palette, also in
  `.streamlit/config.toml`), the escaped HTML builders and a native Altair shot map, cropped to
  where the player shoots from. `views/data.py` caches the pool. Home shows the four computed
  cards; Players is the three questions, with men's and women's lookalike tabs (own game first) and
  a "similar style is not the same level" caveat next to prices. The old radar, percentile chart,
  sidebar filters and Euclidean/σ captions are gone from player pages. Compare, Leaderboard and
  How it works still run the old code, moved verbatim to `views/legacy.py` until C and D.
  Checked in a real browser (Edge via Playwright): a star, a keeper and a women's player. The smoke
  tests were rewritten for the new pages (15 AppTest cases, `tests/test_components.py`).
- **C. Compare.** Two search boxes, a card per player (the colours run through the bars), the
  verdict, a side-by-side per 90, then "are their goals real?" (or save % for keepers). Any two
  outfielders, whatever their position; a keeper against an outfielder gets a plain warning. The
  player page's "Compare X with another player" button prefills player A. Checked in Edge.
- **D. Leaderboard, How it works, cleanup.** The Leaderboard is one sortable table (game, position
  and name filters; a row opens the player). How it works holds all the method, with every figure
  from `metrics.json` or computed live (the per-tournament chart is native). `views/legacy.py`
  (the old code) is deleted, and the app no longer imports matplotlib, so matplotlib, mplsoccer
  and seaborn moved from `requirements.txt` to `requirements-dev.txt`; a runtime-only Python 3.14
  environment runs the smoke tests (the CI `app-runtime` job does the same).
- **E. Docs:** PRODUCT_SPEC rewritten (views, backend map, data flow, decision log, known gaps),
  README, PITCH demo script, ARCHITECTURE, ROADMAP and CLAUDE.md updated.
- Small: `format_rate` is public (two decimals under 1: "0.38 per 90"), and the label reads
  "Non-Penalty Goals" (so `outputs/player_radar_examples.png` was regenerated with the hyphen; the
  other pipeline outputs and `metrics.json` are unchanged).
- **Verified:** 260 tests pass on 3.12; a clean Python 3.14 environment with only
  `requirements.txt` (no matplotlib) passes the smoke and presentation tests (57). Pages checked in
  Edge: Home, Players (star, keeper, women's), Compare, Leaderboard, How it works. A Vega bar chart
  drew shifted off-screen (a `translate(1485,0)` autosize quirk with long labels), so the shot-model
  scores are HTML bars in the site's own style.
- **Open:** the redesigned live app has not been looked at by Guilherme yet (see CLAUDE.md's next
  steps).

---

## 2026-10-10 (evening) — Moved to Google Drive; no code changes

OneDrive ISCTE is being archived into Google Drive, so the working tree now lives in
`G:\My Drive\Projetos\football-analytics-portfolio` with `.git` kept **outside** Drive
(`C:\dev\gitdirs\football-analytics-portfolio.git`, because Drive corrupted `.git/index`), the venv
in `C:\Users\guilh\venvs\football-analytics-portfolio`, and the cache still in `C:\Users\guilh\fap-cache`.
Details in CLAUDE.md ("Where things live") and ML_TOOLING.md. The 33 git-ignored `data/` files were
copied and size-verified; a full snapshot of the old working copy is in Drive under
`OneDrive ISCTE (arquivo)\_snapshots\`. 260 tests pass in the new location. Next steps are unchanged
(CLAUDE.md "Next session, start here").

---

## 2026-10-17 — Cleanup after the move to Drive; MPG Stats looked at (no code changes)

- **Drive clone checked:** clean, in sync with `origin/main`, and a test commit (`00e8edb`) was
  made and pushed from it, so the gitdir-outside-Drive setup works (it stays; ML_TOOLING.md says why).
- **Obsolete copies deleted:** `C:\dev\football-analytics-portfolio` (clean, level with origin at
  `947ad38`; `data/` identical to the Drive clone, only three older docs differed) and the
  corrupted-`.git` copy under `OneDrive ISCTE (arquivo)\...\Foot_Analytics_Port`. That one left an
  undeletable empty `.git`, removed by trashing the folder through the Drive API (ML_TOOLING.md).
  The snapshot zip stays; the original OneDrive ISCTE folder is read-only and was not touched.
- **MPG Stats (mpgstats.fr) evaluated as a data source and parked:** fantasy-game ratings, minutes,
  goals and prices; no shots, no x/y; source and licence not stated. "Real and current" was not
  verified. Findings and a side lead (clubelo.com for Module C) are in DATA.md.
- **Housekeeping:** this file passed 150 lines, so the three 2026-10-02/03 entries moved to
  PROGRESS_ARCHIVE.md, and the "Test commit" line left at the bottom by the test commit is gone.
- **Verified:** docs-only change; the 8 tests in `tests/test_metrics.py` (the doc-lint) pass. The
  full suite was not re-run.
- Next steps unchanged (CLAUDE.md "Next session, start here").

---

## 2026-10-17 (afternoon) — Wyscout 2017/18 (Phase 4e): xG test rejected, ingestion built

Guilherme OK'd the redesigned live app by eye ("looked good"), then chose "xG first, then a
separate 2017/18 pool", in three stages (A ingestion, B pool plumbing, C pages), one commit each.
- **Probe** (scratchpad, not in the repo): figshare collection 4415000, CC BY 4.0, 77 MB zip.
  - Per-90 definitions differ from StatsBomb's: key passes 0.29×, interceptions 4.2×, and no
    pressures or blocks exist. So the players can't share a pool with StatsBomb players.
  - Its pitch is landmark-normalised, so coordinates go through kloppy's transform.
- **xG with 43k Wyscout shots added: rejected.** Mean held-out AUC went from 0.7790 to 0.7773, and
  calibration got worse. A learning curve shows the logistic is saturated at ~1k shots, so it is
  feature-limited. Numbers are in ML_LEARNING_LOG.md (Module A); production xG is unchanged.
- **Stage A, `src/wyscout.py` (new):**
  - Downloads into `<FAP_CACHE_DIR>/wyscout/`.
  - Minutes come from match sheets (red cards and the `"null"` substitutions handled).
  - Positions come from the Wyscout role. Names are unescaped (`Kanté`), and popular names
    are rebuilt ("L. Messi" → "Lionel Messi", "D. Faraoni" → "Davide Faraoni").
  - Nine outfield stats (`WY_ACTION_COLUMNS`) and three keeper stats.
  - `config.Dataset` gained `provider`; `config.WYSCOUT_SETS` holds the five leagues.
  - Real build: 1,503 outfield + 121 keepers, ~10 s per league.
  - Spot checks match the record books: Salah 32, Messi 34, Ronaldo 26, Immobile and Icardi 29,
    Lewandowski 29, Cavani 28, 18 Bundesliga teams. Kane shows 29, not 30, because his
    Stoke goal was credited after review. Median keeper save % is 0.69–0.71 (StatsBomb 0.70).
- **Verified:** 271 tests pass, 11 of them new in `tests/test_wyscout.py`. The app is unchanged
  until stage B.
- **Stage B, plumbing (code only, `app_data/` not rebuilt, so the live app is unchanged):**
  - Every "which columns" question now goes through `similarity.feature_columns_for(group,
    provider)`.
  - Percentiles are computed per (provider, position). Lookalikes and Compare stay within one
    provider, and Compare refuses a cross-provider pair with a page-ready message.
  - Home findings stay StatsBomb-only.
  - `app_data` builds and clusters the Wyscout tables after the StatsBomb ones, so the StatsBomb
    rows keep their order. Market values get a 2018-01-01 anchor for the five 2017/18 leagues.
  - **Key collision:** 329 Wyscout (player, team) pairs already exist in the StatsBomb 2015/16
    rows (Kane at Tottenham). Without a fix they would have picked up the other season's xG and
    value. Wyscout's `player` key now carries " · 2017/18", pages show `nickname` (always filled),
    and `normalize_name` drops the suffix for Transfermarkt matching.
  - 273 tests pass.
- **Stage C, the data and the pages (live):**
  - Rebuild in ~9 min: **3,794 players** (2,170 StatsBomb + 1,624 Wyscout) and 2,909 market
    values, ~98% of the men.
  - The StatsBomb rows, their values and `findings.json` came out byte-identical to the previous
    build. Wyscout values are dated 2017-06 to 2018-06, and the stars look right (Messi and
    Neymar €180M, Kane €120M).
  - Popular names were refined:
    - a lone surname gets the first given name ("Iniesta" → "Andrés Iniesta", "Lombán" →
      "David Lombán");
    - an initial can match a hyphenated given name ("E. Choupo-Moting" → "Eric Choupo-Moting").
  - Pages:
    - the player page tags "(Wyscout data)", shows only the men's list, and its caption says
      why;
    - Compare refuses a cross-provider pair (Kane 2015/16 vs Kane 2017/18);
    - How it works covers the second provider, its silhouettes (Wyscout 0.23–0.28 at K = 2) and
      the updated limits;
    - Leaderboard help text and the Home footer were updated.
  - Pool numbers were updated in CLAUDE.md, the README, PITCH.md and DATA.md (the doc-lint
    caught all of them).
  - The rebuild also rewrote `player_xg_table` and `shots_with_xg`, differing only by float
    noise (≤ 2.4e-13 in xG, same refit). They were restored from git so the commit carries only
    real changes.
- **Verified:**
  - 283 tests pass, including new real-data tests: Salah 2017/18's profile, the provider
    refusals, unique keys, and blank (not zero) pressures/blocks for Wyscout.
  - App smoke tests open a Wyscout page and both kinds of Compare.
  - Read by eye: Salah's lookalikes are Agüero, Immobile, Depay, Dybala and Mbappé. Coutinho
    shows twice in Messi's list (Liverpool + Barcelona, a January transfer), as for StatsBomb
    players.
- **Unresolved (handled in the next entry):**
  - Not checked in a real browser.
  - Home's finding cards stay StatsBomb-only.
  - A few Wyscout names stay as initials ("D. Alli").

---

## 2026-10-17 (late afternoon) — Loose ends: Home price card, initials, page width, after-push check

Guilherme asked for the two open items, a fix for the side margins ("I don't love the space on
both sides of every page"), and an always-on look at the live app after each push.
- **Home price card covers both men's seasons.** Each man is matched within his own provider,
  as on his page. It now reads 91% (681 of 749). The other three cards can't include Wyscout:
  finishing needs xG (PL 2015/16 only), and the cross-game card needs women's leagues.
- **No Wyscout name is left as an initial.**
  - `find_name_candidates` also matches "D. Alli" by surname and initial. The surname is
    compared without spaces, because "N'Diaye" normalises to "n diaye" against Transfermarkt's
    "Ndiaye", but it must be whole words.
  - `app_data.spell_out_initials` then shows the confirmed Transfermarkt name: Dele Alli (who
    also gained his €80M value), Badou Ndiaye, Keita Baldé.
  - 2,911 values. StatsBomb's matches are unchanged.
- **Wider pages.** Content max width went from 1200 px to 1520 px. Running text is capped at
  ~980 px so it stays readable, and mobile padding shrinks. The page title no longer hides under
  the top bar ("HOW IT WORKS" was cut off, live too).
- **After-push check:**
  - CI comes from GitHub's REST API (no `gh`). The live app is checked with the new
    `tools/screenshot.py` (ML_TOOLING.md has why the plain approach failed).
  - Anonymous visits to the live URL got "You do not have access… / 404" while Guilherme, signed
    in, saw the app. He was asked to check in an incognito window, since it may be private.
  - `86cf569`: CI green.
  - **Resolved:** the app had been running on another subdomain
    (`football-analytics-portfolio-tzl6…streamlit.app`), so every documented link hit "You do not
    have access… / does not exist". Guilherme restored `gpfootball-analytics-portfolio`, and an
    anonymous rendered visit now shows the latest deploy (3,794 players, 2,911 values, wider
    pages).
- **Verified:**
  - 285 tests pass.
  - Real-browser screenshots at 1900 px (local): Home, and How it works before and after.
  - The rebuild's xG tables were float-noise only and restored from git.

---

## 2026-11-12 — Night shift: keep-alive, hygiene, shareable links, Phase 5a (full autonomy given)

Guilherme asked for a sweep of the repo after 26 days away, then said "commit and proceed with
everything": one commit and push per item, with the CI and the live app checked after each.
- **The live app was asleep.** An anonymous visit got Streamlit's "gone to sleep" page (open in
  ROADMAP.md since 10-01). Woken by hand, then fixed for good:
  - `tools/screenshot.py` now wakes a sleeping app (clicks the page's button), runs on Linux, and
    exits 1 when its marker is missing.
  - It also reads the app's iframe. On Streamlit Cloud the top document's text is empty, so the
    10-17 version never found its marker on the live URL (ML_TOOLING.md).
  - `.github/workflows/keepalive.yml` runs it every four hours. The Cloud's limit is 12 hours
    without traffic (its docs, read today). Known limit: GitHub pauses scheduled workflows after
    60 days without a commit.
- **Repo hygiene:** `.gitattributes` (LF everywhere; notebooks out of GitHub's language bar, which
  read 87% "Jupyter Notebook"), `pytest.ini` (no `.pytest_cache` in the synced folder), the dev
  container on Python 3.12, and the redesign's mock-ups kept under `docs/redesign-2026-10/`.
- **GitHub front door:** the README opens with what the app answers and a screenshot of its Home
  (`docs/img/app_home.png`), instead of "Phase 8 (deployed 2026-07-09)". It gained a "Data and
  licence" section crediting the four sources. The code is now MIT-licensed (`LICENSE`): Claude's
  pick under the autonomy given, confirmed by Guilherme the same day.
- **Shareable links, and the look at the Wyscout pool** (CLAUDE.md's agreed next step 1):
  - A player's page and a comparison each have their own address, e.g.
    `/players?player=Mohamed Salah&league=Premier League 2017/18` and
    `/compare?player_a=Harry Kane&player_b=Jamie Vardy`. The page rewrites the address in full
    (name, club, league) whenever the player changes, so copying it shares that exact page.
  - A link is followed once per visit. After that the address mirrors the page, so a later pick
    in the search box isn't undone by the address the visit started from.
  - `profile.find_linked_player` forgives case, accents and a missing club or league; a name in
    both seasons' data resolves to the season with the most minutes. An unknown name gets a
    warning and the starting points.
  - Looked at in a real browser (local, through the new links): Salah 2017/18's page (32 goals,
    €80M, lookalikes Agüero, Immobile, Depay, Dybala, Mbappé), Salah against Kane 2017/18, and
    the cross-provider refusal. All read correctly.
  - One fix from that look: a comparison of two players without shot data showed two "n/a"
    panels; it now says so once.
- **Phase 5a, uncertainty on goals − xG** (agreed next step 2; committed locally, not pushed, at
  Guilherme's "we'll review the push later"):
  - xG is out-of-fold (`models.out_of_fold_xg`, 5 folds by match), rebuilt with the new
    `python -m src.app_data --xg-only` (seconds; the player table and prices are untouched).
  - Each player gets a 90% luck range (`narrative.likely_goals_range`), shown as a "What luck
    alone gives" tile (Mahrez: 17 goals, 8–17). How it works quotes the census live
    (`profile.finishing_census`): 8 of 164 outside, 8.1 expected by luck.
  - Home moved: Agüero +6.5 → +6.7 (1 in 22 → 1 in 25), Jerome 1 in 27 → 1 in 26.
  - Model uncertainty measured and left out (~8% of the luck). ML_LEARNING_LOG.md has the numbers.
  - `findings.json` is now written with LF on Windows too.
- **Wild ideas mapped** in ROADMAP.md (Phase 9): no-server app, tournament stories, dbt + DuckDB,
  LLM reports with a fact-check, build-your-own-player, each with a cost and a verdict.
- **The 11 GB cache is gone:** `C:\Users\guilh\fap-cache` doesn't exist, and why is not known. The
  `--xg-only` rebuild didn't need it (it reads `data/`); a full rebuild will download it again.
- **After the push (Guilherme's OK, same day):** CI green, but the live player page had died with
  an `ImportError`. The Cloud ran the new pages against the old `views/data.py` it held in
  memory. Guilherme rebooted the app; Mahrez's page then showed "What luck alone gives". The
  keep-alive now opens that page too, since Home alone hid the break (ML_TOOLING.md). Its first
  run, set off by that push, hit the redeploy and failed; on a push it now waits 150 s.
- **Verified:** 285 tests pass locally before any change; CI green on `cddb68b`; the rewritten
  tool finds the live Home in 8 s and returns 1 for a marker that isn't there.

---

## 2026-11-12 (afternoon) — dbt + DuckDB pilot

Guilherme said "segue" to the proposed pilot (the career pick from ROADMAP's wild ideas).
- **Scope:** the raw-event layer was out, because the 11 GB event cache is gone. The pilot sits on
  what is local: `app_data/shots_with_xg.parquet` → `stg_shots` → `player_xg` and `team_xg`.
- **Tests (14):**
  - not null, unique, and `unique_together` on (player, team);
  - `probability` on every xG;
  - club totals reconcile with the shots;
  - parity: the dbt `player_xg` equals the pandas `player_xg_table.parquet` row for row.
- **The tests can fail:** multiplying xG by 1.0001 failed parity on 463 rows and the
  reconciliation on 1.
- **Runner:** `python -m tools.warehouse` runs the build in memory, with no `.duckdb` file in the
  synced folder. dbt's `target/` and `logs/` go to the temp folder. `--show` prints the club table.
- **CI:** a `warehouse` job on 3.12 with its own `requirements-warehouse.txt` (dbt-core 1.12.7,
  dbt-duckdb 1.11.1, duckdb 2.0.0), so dbt's pins never reach the app.
- **Finding:** Leicester's title season was 67 goals from 67.9 xG, so their finishing was ordinary.
  West Ham were the most above their chances (+7.3), West Brom the most below (−11.1). A penalty
  is worth 0.80 xG on average (91 penalties, 74 scored).
- **Verified:** `dbt build` gave PASS=17 (3 models, 14 tests) locally.

---

## 2026-11-12 (late afternoon) — Build a player (the "Players like Guilherme" toy)

Guilherme picked it after the dbt pilot, and asked to close the session after it.
- **`profile.build_your_own`:**
  - Each slider is a standing within the league (0-1). It becomes the group's league-adjusted
    rate at that quantile, so the built player sits in the lookalikes' own space.
  - It is ranked by the same `rank_matches`. `_lookalikes` and the new function share
    `_match_lists`.
  - Outfield, StatsBomb only. Keepers are refused.
- **`views/build.py`, "Build a player"** in the top navigation:
  - Its first line says it is a toy.
  - A position, 11 sliders, an optional real player to start from, and Reset.
  - A "Your player" summary and the two games' lists. A name opens that player's page.
- **The toy is measured in the real space:** Mahrez rebuilt from his own percentiles finds Mahrez
  first, at distance ~0. Left off, his place goes to Mané and Morales, his own page's lookalikes.
  This is also why a starting player is excluded: at distance ~0 he squashed every other
  closeness bar to nothing.
- All sliders at 50 (the median forward) gives Floyd Ayité (Bastia) and Makenzy Doniak (San
  Diego Wave).
- **Verified:** the full suite passes (new tests in test_profile.py and test_app_smoke.py, the page
  in the every-page smoke). A real-browser screenshot of the page, local.
- **Live: a second half-updated deploy.** The new page threw an `ImportError` on `build_your_own`
  (CI green; Mahrez's page fine) until Guilherme rebooted the app again. Second time in one
  day, so it is an open problem, not bad luck (ML_TOOLING.md; first item in CLAUDE.md's next steps).

## 2026-11-14 — Half-updated deploys: a code fix (`src/freshness.py`)

Guilherme said "resume"; this was item 1 of the agreed order.
- **Cause, as far as known:** a push changes files under the running process, and the process keeps
  the `src.*`/`views.*` modules it already imported. A new page then imports a name the old module
  lacks (`ImportError`) until a reboot.
- **Fix:** `app.py` runs on every rerun. It fingerprints `src/*.py`, `views/*.py` and `app_data/*`
  (size + mtime, stat only) and keeps the last one in `st.cache_resource`. When it changes, it
  drops the project's modules from `sys.modules` and clears `st.cache_data` before any project
  import. The pure parts live in `src/freshness.py`, tested in `tests/test_freshness.py`.
- **Verified locally:** two copies of the app, `--server.fileWatcherType none`, a new name added to
  `src/presentation.py` and imported by How it works. The old `app.py` gave the live app's
  `ImportError`; the new one showed the new code. Freshness + app smoke tests pass (34).
- **Not verified:** on Cloud. The next push that changes a shared module is the real test.

---

---

Older entries (2026-11-12 late afternoon and before): [PROGRESS_ARCHIVE.md](PROGRESS_ARCHIVE.md).

---

## 2026-11-14 (later) — Audit and cleanup

Guilherme asked for an audit and refactor before the dbt expansion, and approved the cleanup.
- **dbt expansion plan recorded** (his notes): ROADMAP.md wild ideas, CLAUDE.md next session.
- **Dead code removed:** the July scouting blurb (`build_scouting_blurb`, `style_intensity_label`,
  `SIGNATURE_STATS_BY_POSITION`; the redesign replaced it with `narrative.py`), two orphaned
  matplotlib charts (`plot_player_radar_comparison`, `plot_diverging_bar`),
  `GK_PER90_LEAGUE_Z_COLUMNS`, an unused numpy import. Kept: `load_360_frames` (Phase 7),
  `load_competitions` and `train_calibrated_gbm` (notebooks). A new test replaces the lost
  label check: every stat a page shows has a label (`STAT_LABELS[stat]` would crash otherwise).
- **Later the same day:** `docs/PITCH.md` deleted (his call; it was stale and hand-refreshed).
  Ruff added (`ruff.toml`, pyflakes rules only; a CI step on 3.12; pinned in requirements-dev):
  it found one redundant import in a test, now fixed.

---

## 2026-11-14 (evening) — dbt expansion, step 1 pilot: raw events → shot features in SQL

Guilherme said "procede" to a pilot of the landing step. Not committed yet.
- **Cache check first:** 3,102 matches cached (events + lineups, 11 GB); all 2,616 match ids of
  `data/manifest.json` are there. The 486 extra are not in the manifest (not looked into).
- **Landing (`src/landing.py`, `python -m src.landing`):** the cache is pickled pandas, which
  dbt cannot read. Each match becomes one Parquet file under
  `$FAP_CACHE_DIR/raw/events/competition_id=…/season_id=…/`. Premier League 2015/16 landed: 380
  matches, 1,313,773 events, 112 MB, ~1 minute. Flags become booleans, locations lists of
  floats, nested columns (freeze frames, tactics) JSON strings. 27 "contract" columns are always
  written, typed, because statsbombpy drops a column from a match where nothing set it.
- **dbt:** source `raw.events` (a `read_parquet` glob, `union_by_name`), `stg_events` (view),
  `int_shot_features` (the SQL twin of `features.extract_shot_features`: geometry, flags, assist
  type by a join to the key pass, score state by two window functions).
- **Parity:** `assert_shot_features_match_pandas` compares it to `app_data/shots_with_xg.parquet`:
  9,908 shots, every column equal. `dbt build`: 31 of 31. Negative control: changing the
  shoot-out filter made the test fail with 5,424 rows.
- **CI is unchanged:** with no raw layer, `tools/warehouse.py` excludes `source:raw+` and runs
  the 17 nodes it ran before (checked locally by pointing `FAP_CACHE_DIR` at nothing).
- **Gotcha (ML_LEARNING_LOG.md):** rounding both sides to 9 decimals is not a float comparison.
- **Next:** the same for the player table (`similarity.py`'s extraction half, with lineups for
  minutes), then the incremental model. The xG model itself stays in Python: SQL builds
  features and aggregates, scikit-learn scores.

---

## 2026-11-14 (night) — dbt expansion, step 1 done: the player table from raw events

Guilherme: "commit e push e procede". The pilot went out as `b509319`; this is the rest of step 1.
- **Landing grew:** lineups, one row per stint (a player's spell in one position), and the
  season's match sheet (the one small download; team names are canonical there). Seven more
  event columns joined the contract, so the Premier League was re-landed with `--force`.
- **Models:** `stg_lineup_stints`, `stg_matches`; `int_team_names` (a source's team name → the
  sheet's), `int_player_match_minutes`, `int_player_seasons` (group by most season minutes),
  `int_player_match_actions` (16 counts, outfield and goalkeeper, as `count(*) filter`);
  marts `player_per90_outfield` and `player_per90_goalkeepers`. The 26 position labels are a
  dbt seed. The action lists and the per-90 SQL are macros, shared with the parity tests.
- **Parity with `app_data/player_per90.parquet`, Premier League 2015/16:** 300 outfield players
  and 27 goalkeepers, same group and nickname, same counts, minutes and rates within 1e-9.
  `dbt build`: 53 of 53. Negative controls: a misspelt tackle and punch failed both tests (300
  and 27 rows); sorting the group minutes the wrong way failed 171 players.
- **Without the raw layer** (CI): 20 nodes, green.
- **Then all nine leagues** (commit after `b205143`): `python -m src.landing --all` landed the
  manifest's 16 datasets (2,616 matches, 796 MB, ~12 min). The parity tests now compare every
  landed league of the app, joined on competition (a `competitions` seed carries the app's
  names): **2,170 players, the app's whole StatsBomb pool** (2,001 outfield + 169 keepers),
  57 of 57 in 58 s. `int_team_names` renamed 40 match/source names. A new warn-level test lists
  app leagues not landed, so parity on one league cannot pass for parity on nine.
  `tests/test_warehouse_seeds.py` keeps the two seeds equal to the Python constants.
- **CI and live app after `b205143`:** tests green; Home renders ("Scout by data").
- **Next:** the incremental model (step 2), dbt docs (3), the app as an exposure (4).

---
