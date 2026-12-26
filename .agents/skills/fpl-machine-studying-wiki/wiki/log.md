# BAMF Dominator Wiki Log

This file is an append-only timeline of all knowledge base updates, source ingestions, and synthesis milestones for the `fpl-dominator` Machine Studying Wiki.

---

## [2026-08-23] initialization | Seed Master Architecture & Core Grimoires
- Initialized `.agents/skills/fpl-machine-studying-wiki/` and symlinked root `wiki -> .agents/skills/fpl-machine-studying-wiki/wiki`.
- Ingested foundational Machine Studying papers (`llm-wiki.md`, `machine-studying.md`, `recursive-language-models.md`) and operational protocols (`BAMF-RFC-001_RIP.md`, `BAMF-RFC-002_TYPE_SAFETY.md`).
- Forged `SKILL.md` defining the 3-Layer Wiki Architecture, 4-Part Mental Model Distillation Schema, and Progressive Disclosure Retrieval Loop.
- Synthesized foundational Grimoires:
  - `wiki/The-Chimera-Optimization-Engine.md` (MILP 0-1 decision variables, budget, position quotas, and GLPK solver rules).
  - `wiki/The-BAMF-CLI-Ritual.md` (The RIP protocol, clipboard HTML extraction, and `bamf finalize` pipeline).
  - `wiki/Temporal-Discounting-and-FDR.md` (Weighted decay fixture difficulty calculations in `grand_synthesis.py`).
- Initialized `wiki/index.md` with master knowledge graph and peripheral vision links.

## [2026-08-23] feature | Season 2025/26 Archival & Multi-Season Rollover Protocol
- Tagged repository state with git tag `season-2025-26-final`.
- Relocated 22 historical gameweek vaults (`gw3`..`gw29`), screenshots, and extraction utilities into `archive/2025-26/`.
- Implemented `bamf archive-season <season_tag>` command in `src/fpl_dominator/bamf.py` for automated end-of-season archiving.
- Updated `.gitignore`, `README.md`, and `wiki/The-BAMF-CLI-Ritual.md` to establish the Season Rollover Protocol.

## [2026-08-23] synthesis | Codify Cold Start & Season Transition Protocol (P4)
- Synthesized `wiki/concepts/The-Cold-Start-and-Season-Transition.md` under 4-Part Mental Model.
- Formalized mathematical resolution of GW1 Total Points ($TP=0$) zero-singularity via decaying Bayesian prior baseline $\alpha_t \in [0, 1]$ over GW1–GW5.
- Documented data ingestion heterogeneity for prior season full-year HTML tables and unconstrained greenfield GW1 treasury state.
- Linked new node to `wiki/index.md` knowledge graph.

## [2026-08-23] ingestion | Ingest 2025/26 Aggregate HTML Dump & Forge Baseline Dataset
- Ingested `archive/2025-26/fpl_player_stats.html` (33,871 lines, dual-header schema).
- Forged `src/fpl_dominator/process_prior_season_html.py` equipped with dual-header decoding, `profile-title` position/club parsing, and historical fallback resolution.
- Extracted all 491 players to `archive/2025-26/fpl_player_stats_2025_26 l.csv` with calculated `Pts_per_90` and normalized canonical team TLAs.
- Added `bamf process-prior-season` command to CLI deck.

## [2026-08-23] refactor | Purge Legacy PuLP & Unify Sovereign Pyomo Engine
- Purged `pulp` from `pyproject.toml` dependencies.
- Consolidated `src/fpl_dominator/chimera_pyomo_v2.py` with standalone Set-Piece Potency enrichment and Final Score calculation.
- Streamlined `src/fpl_dominator/commander.py` to execute exclusively via Pyomo and GLPK solver (`glpsol`).
- Removed `chimera_final_form_v5_production.py` and archived `chimera_scenarios.py`.
- Unified solver configuration parameters in `config.yaml` under `pyomo_solver`.

## [2026-08-23] feature | Ingest 2025/26 Empirical Set Piece Volume & Automate Matrix Synthesis
- Ingested `archive/2025-26/set_pieces.html` (17,758 lines, 455 players with granular delivery metrics).
- Created `src/fpl_dominator/process_set_pieces_html.py` calculating per-90 corner, free kick, and penalty delivery rates.
- Generated `archive/2025-26/set_pieces_detailed_2025_26.csv` and derived empirical `set_pieces.csv` across all 20 Premier League clubs.
- Added `bamf process-set-pieces` command to CLI deck.

## [2026-08-23] feature | Bayesian Prior Cold Start Synthesis & GW1 Finalization
- Implemented `inject_bayesian_prior_baseline()` in `src/fpl_dominator/enrich_with_insight.py` with dynamic decay $\alpha_t = \max(0, 1 - \frac{t-1}{5})$.
- Matched 156 historical players directly to 2025/26 actuals via normalized surname & position joining; imputed 47 new/promoted assets via position PPM benchmarks.
- Reconciled market prices defensively in `update_prices.py` and `process_players_html.py`.
- Successfully executed `bamf finalize gw1`, forging `gw1/squad_prophecy.md` and complete intermediate databases.

## [2026-08-23] config | Recalibrate Pantheon Captaincy Tiers & Harden Namesake Disambiguation
- Updated `config.yaml` with 2026/27 empirical hierarchy: Gods (`Haaland`, `B.Fernandes` @ `1.20x`), Demigods (`Semenyo`, `João Pedro`, `Gabriel`, `Saka`, `Palmer`, `Thiago` @ `1.08x`), purging Salah.
- Hardened `enrich_with_insight.py` with collision-resistant matching respecting initials (`B.Fernandes` vs `M.Fernandes`), club membership, and positional roles (`Cole Palmer` MID vs `Palmer` GKP).
- Finalized initial `gw2/` vault baseline with live GW2–GW6 fixture schedule.

## [2026-09-04] feature | Scenario Forge & Temporal Gradients Engine (RFC-008 & RFC-009)
- Implemented `src/fpl_dominator/temporal_decay.py` with pure functional exponential, linear, step, and flat fixture horizon weighting functions and gradient interpolation.
- Decoupled Pyomo MILP optimization engine in `chimera_pyomo_v2.py` introducing frozen `SquadSolution` dataclass and pure in-memory `solve_chimera_squad()`, eliminating multi-scenario disk collisions.
- Built `src/fpl_dominator/scenario_forge.py` supporting multi-dimensional Cartesian grid search (RFC-008) and continuous parameter gradients (RFC-009).
- Formulated Effective Horizon Depth $\Omega(s) = \sum W_s(t)$ and automated survival curve classification: Immortals ($R=1.0$), Horizon-Dependents, Pure Punts, and Fringe/Volatile.
- Implemented Diff-First noise suppression, visual starting alteration cues (`[X]*`), ASCII terminal formatters, ANSI rainbow color ramps, and automated markdown reports (`gwX/scenario_forge.md`).
- Integrated `bamf forge` command deck into `bamf.py` with `--matrix`, `--model`, `--param-range`, `--steps`, `--diff-first/--full`, and `--color/--no-color`.
- Empirically proved on active GW3 data that Bruno Fernandes (£12.0m, $R=100\%$) is an unconditional Immortal lock, whereas Erling Haaland (£15.5m, $R=60\%$) is a short-horizon Pure Punt.
- Synthesized Living Grimoire nodes `wiki/concepts/The-Scenario-Forge.md` and `wiki/concepts/Temporal-Gradients-and-Survival-Curves.md`, and updated `wiki/index.md`.

## [2026-09-12] feature | The Retrospective Lens & Form Fraud Detection (RFC-011)
- Implemented `src/fpl_dominator/retrospective_lens.py` providing pure extraction of historical fixture difficulties (`FDR_A` for attackers, `FDR_D` for defenders) and per-gameweek delta points from historical vaults.
- Fixed critical latent gremlin in `enrich_with_insight.py` that previously subtracted historical raw points from 38-game Bayesian annualized points; preserved `Raw_TP` defensively.
- Forged `Adjusted_Form` ($\sum \Delta \text{Pts} \times \frac{\text{FDR}_{\text{past}}}{1000.0}$) and `Form_Efficiency` ($\frac{\text{Actual}}{\text{Expected}}$) across all player intelligence databases.
- Parameterized `form_model` ('retrospective' vs 'raw') in `chimera_pyomo_v2.py` and `config.yaml`.
- Integrated `--compare-form` into `scenario_forge.py` and `bamf forge`, automated classification of **Form Frauds** and **Sleepers**.
- Empirically proved on active GW4 data: Ajayi (£4.1m, Hull City) unmasked as a **Form Fraud** (50% robustness, dropped under retrospective lens), while Van Hecke (£4.9m, Spurs) elevated as a **Sleeper** (promoted to Starting XI under retrospective lens).
- Synthesized Living Grimoire node `wiki/concepts/The-Retrospective-Lens-and-Contextual-Form.md` and updated `wiki/index.md`.

## [2026-09-12] protocol | Canonical RFC Archival Protocol & Layer 1 Ingestion
- Codified canonical RFC lifecycle: active proposals reside in `specs/`; completed/verified RFCs migrate into Layer 1 (`wiki/raw/specs/`) as immutable ground truth.
- Migrated completed RFCs (`RFC-001`, `RFC-002`, `RFC-004`, `RFC-008`, `RFC-009`, `RFC-011`) into `wiki/raw/specs/` via git history-preserving renames.
- Forged `specs/README.md` cataloging the RFC lifecycle and mapping active vs ingested RFCs.
- Updated `wiki/raw/sources.md` with Section 5 tracking all 11 architectural RFCs and linked in `wiki/index.md`.

## [2026-09-12] test | Dan Luu Testing Heuristics & Defensive Invariant Crucible
- Implemented comprehensive 14-test battery in `tests/test_retrospective_lens.py` following Dan Luu's Testing Heuristics.
- Established independent mathematical oracle re-derivation without production helpers or shared module state.
- Identified and exterminated critical fallback gremlin: snapshot missingness previously evaluated Bayesian annualized `TP` divided by lookback weeks, inflating un-snapshotted defenders (Mitchell, Van Hecke) to >220 Adjusted Form; fixed to `Raw_TP / max(1, current_gw - 1)`, vaulting Riccardo Calafiori to #1 starting Arsenal defender.
- Added structured property-based testing verifying non-negativity, parity identity ($FDR=1000 \implies \text{Form}=\text{Raw}$), monotonic difficulty scaling, and FDR $\le 800$ clamping.
- Verified real-world vault integration on `gw1`–`gw4` databases (Haaland 13pt haul delta in GW3).
- Updated `README.md` with Dan Luu testing methodology, architectural flowchart, and test manifest.

## [2025-01-23] recovery | Surgical Point Rewind & Look-Ahead Bias Purge
- Resolved critical data pollution in `gw7` vault where subsequent GW8 points had been ingested into historical totals.
- Developed a name-mapped subtraction protocol to excise GW8 GWP from GW7 TP without requiring full vault re-import.
- Forged `wiki/raw/point-rewind-recovery.py` as an immutable record of the recovery logic.
- Synthesized `wiki/concepts/Data-Integrity-and-Point-Rewind.md` detailing the "Surgical Purge" pattern and the danger of non-idempotent recovery scripts.
- Purged 61 affected players across 7 positional HTML files.
- Updated `wiki/index.md` and `wiki/log.md` to institutionalize the recovery protocol.

## [2026-10-18] feature | Automated Ingestion Pipeline & Dan Luu Contract Oracle (RFC-012)
- Formalized `specs/RFC-012_Pipeline.md` with end-to-end Mermaid sequence diagram, resilient React-Aria and FFS selectors, multi-page pagination protocols, and zero-leak secrets architecture.
- Forged `tests/test_ingest_contract.py` implementing an independent verification oracle and Dan Luu testing crucible; verified bit-parity on `gw7` and confirmed defect detection on `gw8`.
- Implemented `src/fpl_dominator/vault_contract.py` providing `verify_vault_contract()` and `assert_vault_contract()` invariant gates.
- Implemented `src/fpl_dominator/ingest_playwright.py` with OneTrust cookie dismissal, FPL/FFS credential handling, multi-page positional table harvesting, and atomic staging.
- Added `bamf fetch [gwX]` command to CLI deck and expanded `bamf rip` with `gkp2`.
- Deployed `.github/workflows/fpl_data_ingest.yml` for scheduled pre-deadline automated ingestion and commit-back.
- Diagnosed and resolved live portal friction: navigated Ping Identity SSO (`account.premierleague.com`) challenge redirects, neutralized late-injected OneTrust banners (`#onetrust-banner-sdk`) via asynchronous barriers, switched React ARIA radiogroup to List view, synchronized FFS Season Ticker to 5 GWs horizon (`37,311 bytes`), and verified 100% Invariant Contract Oracle pass.
- Executed live full gauntlet (`bamf finalize gw8`) on freshly harvested automated data, forging `gw8/squad_prophecy.md` via GLPK MILP solver; maintained 55 passing unit and contract tests in 3.4s.
- Synthesized Living Grimoire node `wiki/concepts/Automated-Data-Ingestion-and-Contract-Oracle.md` and indexed in `wiki/index.md`.

## [2026-10-18] feature | Modern Static Type Safety & The Ty Verification Gate (RFC-013)
- Forged `specs/RFC-013_Static_Type_Safety_With_Ty.md` formalizing zero-diagnostic static typing with Astral's `ty` Rust-based type checker.
- Eradicated 75 static typing diagnostics across `src/` and `tests/`:
  - Replaced Python built-in `sum()` over Pyomo expressions with `pyo.quicksum()`, resolving generator overload failures and speeding up linear expression tree generation.
  - Implemented `@overload` signatures for `forge_pyomo_squad()` enabling compile-time return shape narrowing (`bool` vs `Tuple[bool, DataFrame, DataFrame]`).
  - Switched `solver_config` parameter typing to covariant `Optional[Mapping[str, object]]` to support subtype dictionary parameters without variance friction.
  - Hardened config extraction with defensive `_get_float` and `_get_int` helpers and type validation.
  - Replaced Playwright `**context_kwargs` dynamic unpacking with explicit named parameters, eradicating 36 overload diagnostics.
  - Added type guards and assertions for environment credentials, BeautifulSoup attributes, table header tags, and CSV price string formatting.
  - Formalized `PlayerMetadata` TypedDict in `scenario_forge.py`.
- Integrated `ty` into `pyproject.toml` dev dependencies and updated `README.md` quality gates.
- Achieved **zero diagnostics** with `ty check src tests` while passing all 55 unit tests and ruff format/lint checks.

## [2026-10-18] test | Dan Luu Test Crucible & Rich Type Surface Expansion (RFC-013 & RFC-004)
- Enriched `SquadSolution` in `src/fpl_dominator/chimera_pyomo_v2.py` with rich, strongly-typed domain properties:
  - `formation`: Standard FPL starting formation string derived from starter position distribution (e.g., `'3-5-2'`, `'4-4-2'`).
  - `captain` / `vice_captain`: Strongly-typed surname properties resolving top-2 starters by `Final_Score`.
  - `position_costs`: Granular dictionary mapping position TLAs to expenditure across the 15-man squad.
  - `red_zone_starters`: Filtered list of starters facing fixture difficulty `FDR > 1250.0`.
  - Empty/undersized pool defense: Gracefully returns an unsuccessful `SquadSolution` when candidate pool has `< 15` players.
- Formalized `WildcardEvaluationResult` TypedDict in `src/fpl_dominator/wildcard_evaluator.py` documenting the complete 17-key contract for squad divergence analysis.
- Expanded `tests/test_in_memory_solver.py` (from 4 to 11 tests) applying Dan Luu Testing Heuristics:
  - **Principle 1 (Edge Cases):** Impossible astronomical budget infeasibility, empty and undersized (<15 players) DataFrame guard, string-coerced hyperparameter extraction, and unrecognized form model fallback.
  - **Principle 2 (Independent Oracle):** Implemented `_independently_verify_fpl_rules` verifying all 15 FPL combinatorial rules, subset/disjointness laws, positional quotas, 3-per-club ceilings, and budget conservation without Pyomo.
  - **Principle 3 (Property Invariants):** Validated `@overload` return signatures for `forge_pyomo_squad()` and rich domain properties.
- Forged `tests/test_wildcard_evaluator.py` (3 tests) covering the RFC-004 Wildcard Evaluator:
  - **Principle 1 (Edge Cases):** Missing vault directory `FileNotFoundError` handling.
  - **Principle 2 (Independent Oracle):** Implemented `_independently_rederived_wildcard_decision` independently re-deriving Path A (Hold), Path B (Mini-Wildcard), Path C (Wildcard Now), and dynamic threshold curves without production helpers.
  - **Principle 3 (Property Invariants):** Contract invariant verification on `WildcardEvaluationResult` ensuring formation validity and transfer conservation ($15 - \text{players\_to\_keep} = \text{transfers\_needed}$).
  - **Principle 4 (Real Vault):** Historical integration test against `gw3` production vault artifacts.
- Maintained **zero diagnostics** with `uv run ty check src tests`, zero Ruff lints, and 100% test pass rate across 65 tests in ~3.8s.


## [2026-10-24] ingestion | Ingest Astral uv-ty Integration Blog & Forge Unified Toolchain Grimoire
- Ingested `wiki/raw/docs/uv-ty-integration-astral-blog-2026.md` from Astral's "Bringing uv and ty together" blog post into Layer 1.
- Synthesized `wiki/concepts/UV-Ty-Unified-Toolchain-Integration.md` under the 4-Part Mental Model:
  - Sovereign Law: Unify uv, ruff, and ty into a single Astral toolchain via `uv check` and `[tool.ty]` configuration.
  - Documented the gap: project at uv 0.11.6 (no `uv check`), ty 0.0.89 with zero `[tool.ty]` config, manual CLI invocation only.
  - Mapped upgrade path: uv ≥ 0.12.3, `[tool.ty]` pyproject.toml config, `uv check` in CI/README, pre-commit hook.
- Updated `wiki/index.md` knowledge graph (new R4 node) and operational protocols section.

## [2026-10-24] upgrade | uv 0.11.6 → 0.13.5 & Unified `uv check` Integration
- Upgraded uv from 0.11.6 to 0.13.5 via `uv self update`, unlocking the `uv check` command.
- `uv check` auto-downloaded ty 0.0.91 (from lockfile 0.0.89), surfacing 48 new Pyomo `Component` type diagnostics (`not-subscriptable`, `not-iterable`) in `chimera_pyomo_v2.py` and `wildcard_evaluator.py`.
- Added `[tool.ty]` configuration to `pyproject.toml`:
  - `[tool.ty.environment]` targeting `python-version = "3.10"` (matching `requires-python` floor).
  - `[tool.ty.src]` with explicit include/exclude paths replacing ad-hoc CLI arguments.
  - `[tool.ty.analysis]` with `replace-imports-with-any = ["pyomo.**"]` to handle Pyomo's fundamentally incomplete type stubs.
  - `[[tool.ty.overrides]]` relaxing `redundant-cast` in test directories.
- Eradicated all 48 diagnostics via surgical `replace-imports-with-any` config (zero code changes required).
- Updated `README.md` quality gate: `uv run ty check src tests` → `uv check` (reads config from `[tool.ty.src]`).
- Re-locked `uv.lock` and verified complete fortress integrity: 0 ruff issues, 61 files formatted, 0 ty diagnostics, 65/65 tests passing in 3.9s.


## [2026-10-24] feature | Pre-commit Hooks, CI Quality Gate Workflow & Dockerfile Verification Stage
- Created `.pre-commit-config.yaml` with ruff (v0.16.5, lint + format) and ty (v0.0.91, via `uv check`) pre-commit hooks.
- Created `.github/workflows/quality_gate.yml` — dedicated push/PR CI workflow enforcing ruff lint, ruff format, `uv check` (ty static types), and full unittest battery on `ubuntu-latest` with `astral-sh/setup-uv@v6`.
- Added Stage 2 (`verifier`) to `Dockerfile` — build-time `uv check` gate that fails the Docker build on any ty diagnostic before the runtime image ships. Tests and ty artifacts are isolated in the verifier stage and excluded from the final `runner` image via multi-stage build.
- Updated `docker_publish.yml` trigger paths to include `src/**` changes.
- Updated `README.md` with Section 5 (Pre-Commit Hooks setup) and expanded CI/CD Automation manifest.
- Verified complete fortress integrity: 0 ruff issues, 61 files formatted, 0 ty diagnostics via `uv check`, 65/65 tests passing in 3.9s.

## [2026-10-24] diagnosis | GHCR Phantom `unknown/unknown` Architecture & Provenance Attestation
- Diagnosed `ghcr.io/ianchanning/fpl-dominator-runner` package page showing two platform rows (`linux/amd64` + `unknown/unknown`) under a single tag (`sha-26966c6`).
- Verified against the live registry (anonymous GHCR token + `GET /v2/<image>/manifests/<tag>`): the tag resolves to ONE OCI index with two members — the real `linux/amd64` image manifest (`sha256:7fa1dfe…`) and an 838-byte sibling annotated `vnd.docker.reference.type: attestation-manifest` (platform `unknown/unknown`, `vnd.docker.reference.digest` → the image manifest). Not two OS/architectures.
- Root cause: BuildKit ≥ 0.13 / Docker 25+ bundles SLSA build-provenance attestations by default into `buildx --push`; `docker/build-push-action@v7` left provenance enabled. GHCR's UI flattens index members and labels the platform-less attestation `unknown/unknown`. `docker pull` by tag is unaffected (index resolution picks the amd64 member).
- Surgical fix (MSIP, one line): `provenance: false` on the build step in `.github/workflows/docker_publish.yml` — future tags ship as bare single-manifest images with a clean registry page.
- Synthesized Living Grimoire node `wiki/concepts/GHCR-Provenance-Attestation-Gremlin.md` and linked in `wiki/index.md`.
- Executed legacy purge: pushed fix to master (1d8310f) → clean rebuild self-triggered (run 40105048009, `latest` + `sha-1d8310f` now bare single manifests) → one-off `ghcr_legacy_purge.yml` (workflow_dispatch, `packages: write`, GITHUB_TOKEN) deleted all 12 pre-fix versions (HTTP 204 × 12). Two RUDs occurred en route (jq `tags` string-array shape; `for in $IDS` word-splitting) — both logged to the Hard-Won Wisdom RUD Ledger (entry 4) and the forensics addendum of the concept node. Throwaway workflow deleted after final verified run; registry now holds exactly `latest` + `sha-1d8310f`, no phantom `unknown/unknown` rows.

## [2026-10-28] rud | Container Runner RUD (run 40661580420): Missing `git` & Invisible Venv
- Forensics on run 40661580420 (first live fire of the containerized `fpl_data_ingest.yml` post-`23f1abd`): "Mark Workspace as Git Safe" exited 127 (`git: not found`) — the `fpl-dominator-runner:live` image (python:3.12-slim + glpk-utils + ca-certificates) ships **no git**. `actions/checkout@v7` had "succeeded" only via its silent **tarball fallback**, meaning the workspace had no `.git` and the terminal "Commit & Push Harvested Vault" step was structurally doomed too.
- Empirically confirmed latent second bug: without `VIRTUAL_ENV`, `uv pip install --no-deps -e .` from CWD `/github/workspace` aborts with `No virtual environment found` (exit 2), since the venv is baked at `/app/.venv` and invisible to CWD walk-up discovery.
- Live-image check (`docker run`) verified: `git` MISSING, `VIRTUAL_ENV` empty, `uv`/`glpsol`/venv healthy. Last green ingest (40062040180) predates the container switch — the containerized pipeline had never run green.
- Surgical Dockerfile fix (2 lines + comments): `git` added to the builder apt-get install; `ENV VIRTUAL_ENV=/app/.venv` pins `uv pip`/`pip`/`python` to the baked venv from any step CWD and guarantees the editable re-link binds `fpl_dominator` to the fresh checkout (not stale image-baked `src/`).
- Local dress rehearsal (bind-mounted workspace into `fpl-dominator-runner:fixtest`): git 2.39.5 OK → `uv pip install --no-deps -e .` re-linked editable → `fpl_dominator.__file__` printed the workspace path → `bamf --help` banner. All three previously failing/latent steps green.
- Forged Grimoire node `wiki/concepts/Container-Runner-Pitfalls.md` (4-Part schema incl. verification protocol: replay failing steps in rebuilt image; import-path assertion is the load-bearing check); linked in `wiki/index.md` (R5).
- Noted pre-existing doc drift: README claims ingest cron "Fridays 12:00 & 16:00 UTC"; live cron is `0 12 * * 3` (Wed 12:00 UTC, single fire). Not touched — scope discipline.
- Deployment path: push to master → `docker_publish.yml` auto-rebuilds `latest` → re-dispatch `fpl_data_ingest.yml`.

## [2026-10-28] resolution | RUD 40661580420 Closed — First Full-Green Containerized Harvest
- Pushed `3d80505` → `docker_publish.yml` rebuilt & republished `fpl-dominator-runner:latest` (with baked `git` + `VIRTUAL_ENV=/app/.venv`).
- Re-dispatched `fpl_data_ingest.yml`: run `40693393108` green in 1m45s (2026-10-28 13:06 UTC) — the pre-baked container pipeline's first end-to-end success; every previously failing/latent step (safe.directory, real git checkout, venv-discovery, editable re-link, commit & push) executed clean.
- Production confirmation of the terminal link: the autonomous harvester pushed `c289c00 chore(data): automated headless ingest for gw9 [skip ci]` to master with the complete `gw9/` vault incl. `squad_prophecy.md`.
- Rectified `README.md` schedule drift: "Fridays (12:00 & 16:00 UTC)" → "Wednesdays (12:00 UTC)" matching live cron `0 12 * * 3` (single pre-deadline fire, confirmed by the Dreamer as the intended schedule).
- Appended Resolution section to `wiki/concepts/Container-Runner-Pitfalls.md`; the RUD ledger entry is now closed with production evidence, not just local rehearsal.

## [2026-10-28] rud+fix | gw9 Injury Leak: João Pedro Drafted Despite INJURY — MAX-Severity Reconciliation
- **RUD:** gw9 prophecy drafted João Pedro (Chelsea FWD) into the starting XI despite his injury. Chain of causation: `squad.csv` (FPL squad page) says `INJURY`; `forwards.csv` (FPL market table) says `OK`; the two scrapes disagree, and `forge_cauldron` purged only the market-derived pool → `Status=OK` survived → enriched → FINAL → Chimera → starting XI. Saka had the same split (was also not selected, but same latent defect).
- Note: initial forensic `rg "joao"` probes false-negatived on the accented `ã` (byte-level matching) — surname-based probing (`rg "pedro"`) located the rows. RUD-lesson: search by ASCII-unique substrings, never accented given names.
- Arch insight: `update_prices.reconcile_timeline` (the "bend market to personal history" stage) reconciled Price only, never Status — the squad page's status was dead data in the pipeline.
- **Fix (surgical, `forge_cauldron.py` only):** typed severity ladder `{OK:0, DOUBT:1, INJURY:2}` + `_max_severity_status` (commutative, unknown-yields-to-known). `forge_cauldron` now reconciles `squad.csv` Status into the pool by `(Surname, Position)` with MAX severity *before* the INJURY purge — universal, since the cauldron runs first on every solver entry path.
- **Test battery (Dan Luu, `tests/test_injury_reconciliation.py`, 17 tests):** 3×3 law matrix + unknown-token masking; 7 synthetic-vault edge cases (the João case, no-downgrade, DOUBT propagation, legacy paths); real-gw9 integration on a throwaway copy with Layer-1 byte-immutability asserted via frame equality → pool 240→238, João+Saka excluded, zero INJURY in pool, DOUBT players upgraded-but-eligible.
- Full fortress: 82/82 tests, ruff check + format clean, ty (`uv check`) clean (incl. a self-caught `Dict[str, List[List]]` empty-generic typing sin in the new test helper — replaced with `Dict[str, List[Tuple[str, str, str]]]`).
- Forged Grimoire node `wiki/concepts/Injury-Status-Reconciliation.md` (4-Part schema) + linked `wiki/index.md` (P5). Committed `gw9/squad_prophecy.md` left as historical record (no history edits — Layer-1 immutability); fix + tests protect future gameweeks.


## [2026-12-05] feature | Evidence.dev + DuckDB Interactive Intelligence Dashboard (Tracer Bullet)
- Built normalized multi-GW analytics exporter `src/fpl_dominator/dashboard_export.py` and wired `bamf dashboard` (`--out`, `--build`, `--dev`) into `src/fpl_dominator/bamf.py`.
- Exports 10 clean typed tables (`config_meta`, `players`, `gw_summary`, `xi_matchup`, `squad_audit`, `fixtures`, `scenario_forge`, `form_frauds`, `retrospective`, `retrospective_players`) across `gw1..gw14`, normalizing schema drift, Markdown prophecies, and Scenario Forge matrices while calling live `compute_positional_fdr_multiplier` and `config.yaml` (`max V3 decomposition residual = 0.0000`).
- Engineered 7-page static Evidence.dev v40 + DuckDB-WASM dashboard under `dashboard/` with crisp Light-first theme (reactive Light/Dark switcher + perceptually uniform Viridis continuous colorscales via `chartTheme.js`) and 6 custom SVG ECharts components (`ParetoFrontierChart`, `ScoreBreakdownChart`, `XiMatchupChart`, `FixtureHorizonHeatmap`, `ScenarioForgeMatrix`, `RegimeShiftChart`), spotlighting Value Pareto Frontiers and exact Chimera V3 predicted-score decomposition.
- Caught & neutralized DuckDB CSV type-sniffer date gremlin (`"3-4-3"` sniffed as `0003-04-03` → en-dash `"3–4–3"`), Evidence SSR chained-query `${query}` syntax, backtick-escaped Svelte interpolations, and chronological `sort={false}` on retrospective trajectory charts via headless Playwright full-page visual QA across all 7 routes.
- Wired automated GitHub Pages deployment in `.github/workflows/dashboard_pages.yml` triggering on vault pushes (`bamf finalize` / `bamf forge`) and `workflow_run` completion of `fpl_data_ingest.yml`.
- Authored Dan Luu invariant test suite `tests/test_dashboard_export.py` (independent brute-force Pareto dominance oracle, exact Chimera V3 component oracle, forge parser, and 14-GW real-vault integration) and distilled Living Grimoire node `wiki/concepts/Evidence-DuckDB-Dashboard-Architecture.md`.

## [2026-12-05] rud+fix | Evidence Dev Mode Stall on `/forge` (`Heatmap must use with visualMap`) & Dropdown Reverse-Default Thrash
- **RUD:** Live `evidence dev` mode stalled permanently with `loading...` on `/forge` (leaving `ScenarioForgeMatrix` axes-only and freezing `forge_counts`, `form_audit_scatter`, and `form_table`), while single-select `<Dropdown>`s defaulted to `GW1`/`GW3` in dev mode and triggered a double-fetch query waterfall on every route.
- **Root Causes (proven via Playwright live-dev profiler):**
  1. ECharts 5 throws synchronous uncaught `Error: Heatmap must use with visualMap` whenever `series: [{ type: 'heatmap' }]` omits a `visualMap` block; in dev mode this aborted Svelte's reactive flush cycle mid-render and froze downstream queries.
  2. Evidence `<Dropdown>` without a static `defaultValue` waited for async `buildInputQuery`, flipped `$inputs[name]` to the tail option (`GW1`/`GW3`) on tick 1, and triggered a redundant second DuckDB-WASM pass across every page; chained `${query}` subqueries amplified latency serially.
- **Surgical Fixes:**
  1. Added `visualMap: { show: false, min: 0, max: 3, ... }` to `dashboard/components/ScenarioForgeMatrix.svelte` and passed `data={loaded}` to all 6 custom `<ECharts>` wrappers.
  2. Added static `<DropdownOption value="latest" valueLabel="Latest GW" />` + `defaultValue="latest"` with numeric `value="gw"` and `coalesce(try_cast(... as integer), latest_gw)` across all 7 pages — zero hardcoded GWs, instant tick-0 selection, zero double-fetch thrash.
  3. Replaced serial chained `${query}` blocks with direct parallel `fpl.*` scans across all pages and added `bamf dashboard --preview` for zero-dev-overhead local browsing.
- **Verification:** Live `evidence dev` Playwright click-through across all 7 routes + interactive `GW14 → GW3` dropdown switch passed with `0` errors, `0` stuck queries, and sub-second transitions; `evidence build:strict` green.

## [2026-12-05] feature | Per-GW Gaussian Probit FDR Ranking for `finalize` & `forge` (+26.0 Walk-Forward)
- Diagnosed structural non-normality & positional bias in raw FFS FDR across 1,400 fixtures (`FDR_A` mean `1161.8` / skew `+0.82` vs `FDR_D` mean `1195.7`, 249-row `1201` neutral clump).
- Benchmarked 50+ ranking formulations (Per-GW vs 5-GW Window, Gaussian Probit vs Linear Uniform, Unified vs Dual Red Zone) out-of-sample across all 17 vaults in `scripts/judge_walkforward.py`.
- Implemented configurable `rank_fdr_series`, `apply_fixture_fdr_ranking`, and `extract_fdr_ranking_params` in `src/fpl_dominator/grand_synthesis.py` using pure Python stdlib (`statistics.NormalDist().inv_cdf`), defaulting to `gaussian_per_gw` (`center=1200.0`, `scale=90.0`) while preserving `Raw_Effective_FDR_Horizon_5GW` audit columns and `n <= 1` single-row fallback.
- Wired `config.yaml` (`temporal_discounting.fdr_ranking_mode/center/scale`) through `perform_grand_synthesis` (`bamf finalize`), `run_scenario_matrix` (`bamf forge`), and `dashboard_export.py` + `FixtureHorizonHeatmap.svelte` (default `Per-GW Gaussian Rank (Solver 1:1)` view alongside `Raw FFS Quantile` and `Symmetric Linear`).
- Authored 7 Dan Luu mathematical oracle & invariant tests in `tests/test_fdr_ranking.py`; re-finalized `gw14` (`finalize`, `forge`, `dashboard --build`) with `0.000000` V3 reconstruction residual.
- **Verification:** `scripts/judge_walkforward.py` jumped **`930.0 → 956.0 (+26.0, 6W–0L–11T undefeated)`** (`curr 498.0`, `arch 458.0`); 107/107 unit tests passing, 0 ruff lint/format errors, 0 `uv check` (`ty`) diagnostics, strict Evidence build + Playwright 7-route QA green.
- Updated `wiki/Temporal-Discounting-and-FDR.md` with Section 5 mathematical specification.

## [2026-12-26] optimization | `/forget-team` Amnesia Tournament Champ `ad529e2` (+2.56 Combined, +328 5-GW Pts)
- **External Judge v2 (`scripts/judge_walkforward.py`):** Replaced single-horizon 1-GW scoring with multi-horizon composite (`0.50*MILP/GW + 0.35*(12*Top15/GW) + 0.15*(100*rho)`) across 46 clean transitions (`h1=19`, `h3=15`, `h5=12`), excluded contaminated `gw8->gw9` / `gw9->gw10` / legacy `arch/gw10`, unioned raw positional CSVs under NFKD keys, masked 137 legacy archive `Form_Factor == TP` pagination bugs, and hardened `scripts/judge_worktree.sh` to execute from `$MAIN_ROOT` under a 395-file SHA-256 lock.
- **2-Round Parallel 4-Worktree Tournament (`arch` Train vs. Unseen `curr` Holdout):**
  - Round 1 Winner (`dc790a6`): `signed_log1p(|form|/6.0)*0.95` + `spp_scale=0.42` lifted `arch` (`48.0785 → 51.4723`) and unseen `curr` holdout (`50.4404 → 51.2201`, `1GW=1100.0`).
  - OOS `2026-27` `SPP` Bucket Audit (zero leakage via `2025-26` `set_pieces.csv`): discovered concave plateau at `SPP~5.5` (`0→13.96`, `0.1–3→15.66`, `3.1–6→17.35`, `6.1–10→17.20`), explaining why linear `spp_scale=0.75` (`fc6ed6a`) over-rewarded `SPP=10` outliers (`Garner`/`Szoboszlai`).
  - Round 2 Winner (`ad529e2`): Added `spp_cap: 5.5` alongside `spp_scale: 0.75` and `signed_log1p(|form|/6.0)*0.95`, preserving talisman upside while erasing `SPP=10` distortion.
- **Holdout & Horizon Verification (`f797178 → ad529e2`):**
  - Combined composite: **`49.4617 → 52.0203 (+2.5586)`** (`arch: 48.0785 → 51.9946 [+3.9161]`, unseen `curr: 50.4404 → 52.0496 [+1.6092]`).
  - Realized MILP XI+C deltas: **`1-GW: +50.0 pts`** (`1069 → 1119`), **`3-GW: +210.0 pts`** (`2222 → 2432`), **`5-GW: +328.0 pts`** (`2792 → 3120`).
- **Rejected Traps (logged in `CONVENTIONS.md`):** over-damped form (`scale=4.0, w=1.35`), `strip_captaincy_bias` (`curr -0.42`), flat `[1.0..0.27]` & myopic `[1.0,0.25..0.01]` weights (overfit `arch`), `spp_fdr_exp` `0.20`/`0.90` vs `0.50`, uncapped `spp=1.00`, and under-scaled `log1p*2.2` / `sqrt*1.15`.
- **Integration & Gates:** Synced `dashboard_export.py` (preserving `0.000000` reconstruction residual across `GW14`–`GW17` incl. pre-saturation vaults), updated `dashboard/pages/anatomy.md`, added 3 Dan Luu oracle tests in `tests/test_scoring_saturation.py`, re-finalized `gw17` (`finalize`, `forge`, `dashboard --build`), passed `117/117` tests (`skipped=3`), `0` ruff errors, `92` formatted files, and `0` `ty` diagnostics.
