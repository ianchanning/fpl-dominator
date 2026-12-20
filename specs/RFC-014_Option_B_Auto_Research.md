# RFC-014: Option B — Full Auto-Research ("Strip the Hand-Crafting")

- **Status:** Proposed
- **Date:** 2026-12-20
- **Author:** Nyx & The Dreamer (`fpl-dominator`)
- **Supersedes / Extends:** Hand-crafted `config.yaml` priors (`form_lookback_weeks`, `captaincy_tiers`, `fdr_def_exponent`, `fdr_att_exponent`, `spp_scores`, `red_zone_limit`, `fixture_weights`)

---

## 1. Motivation: Why Strip the Hand-Crafting?

Option A (`deann_div_gw`, `form_factor_weight = 0.08`, `spp_scale = 0.20`) proved two foundational truths:
1. **Cumulative `TP` was drowning out current form:** Normalizing `PP` to a per-GW rate (`PP / current_gw`) lifted the 17-vault walk-forward judge from **`956.0 → 984.0 (+28.0)`** and improved Top-15 realized points across **1-GW, 3-GW, and 5-GW** horizons.
2. **A single MILP score can be fooled ("built on sand"):** A configuration that scores `+9.0` on `judge_walkforward.py` (`Peak Current 0.10/0.10`) can simultaneously *degrade* Top-15 rank quality (`4.44 → 4.23` at 1-GW, `17.63 → 17.32` at 5-GW).

Yet even after Option A, the core scoring equation still rests on **hand-crafted heuristics**:
- Arbitrary `captaincy_tiers` (`Gods: 1.10`, `Demigods: 1.00`)
- Fixed `form_lookback_weeks: 2` (2-GW boxcar sum instead of 3-GW, 4-GW, or exponential decay)
- Hand-tuned `fdr_def_exponent: 1.90`, `fdr_att_exponent: 1.10`, `red_zone_limit: 2`, and `spp_scores`

**RFC-014** replaces intuition with **systematic, out-of-sample auto-research** across both the **2025-26** (`archive/2025-26/gw11..gw21`) and **2026-27** (`gw4..gw15+`) vaults.

---

## 2. The Search Space ("Everything on the Chopping Block")

| Dimension | Current Value | Candidate Search Space | Hypothesis Tested |
| :--- | :--- | :--- | :--- |
| **Baseline Rate** | `deann_div_gw` | `raw`, `deann_div_gw`, `deann_div_played` | Cumulative vs. per-GW vs. played-GW rate |
| **Form Window** | `lookback: 2` | `1, 2, 3, 4` GWs + exponential decay ($\lambda \in [0.4, 0.9]$) | Optimal recency half-life for "on fire" |
| **Form Metric** | `Adjusted_Form` | `Adjusted_Form`, `Raw_Form`, `Form_Efficiency`, blended | Fixture-adjusted vs. raw vs. efficiency ratio |
| **Captaincy Tiers** | `Gods: 1.10`, `Demigods: 1.00` | **Removed (`1.00` flat)** vs. data-driven `PP/GW` tiers | Do hardcoded player names help or overfit? |
| **SPP Weights** | `spp_scale: 0.20`, fixed table | `spp_scale ∈ [0.0, 0.50]` + penalty/FK/corner ratios | True marginal value of set-piece duties |
| **FDR Elasticity** | `def=1.90, att=1.10` | `def_exp ∈ [0.5, 3.0]`, `att_exp ∈ [0.3, 2.5]` | Asymmetric clean-sheet vs. attacking sensitivity |
| **Red Zone Gate** | `threshold=1250, limit=2` | `threshold ∈ [1200, 1325]`, `limit ∈ [1, 5]` | Hard constraint vs. soft penalty |
| **Horizon Weights** | `[1.0, 0.35, 0.15, 0.05, 0.02]` | Exponential $\alpha \in [0.1, 0.9]$ & flat | Optimal 5-GW temporal discount curve |

---

## 3. Anti-Overfitting Protocol (Cross-Season Train / Test Split)

To guarantee zero curve-fitting to a single season's meta:

1. **Forward Split (Train `2025-26` → Test `2026-27`):**
   - **Train Set:** `archive/2025-26/gw11..gw21` (8 clean 1-GW transitions, 6 3-GW, 5 5-GW).
   - **Holdout Test Set:** `gw4..gw15+` (9+ clean 1-GW transitions, 7 3-GW, 5 5-GW).
2. **Reverse Split (Train `2026-27` → Test `2025-26`):**
   - Confirms discovered invariants generalize **backwards** across different FPL seasons, rules, and player pools.
3. **Legacy Archive Hygiene:**
   - Mask or recompute the legacy `Form_Factor == TP` pagination artifact in `archive/2025-26/gw12..gw20` prior to optimization so search agents cannot exploit frozen CSV bugs.

---

## 4. Multi-Objective Judge (No "Built on Sand" Trap)

Every candidate configuration MUST be scored on **two independent axes**:

1. **MILP Walk-Forward Points (`scripts/judge_walkforward.py`):**
   - Total realized 1-GW points (including 2x Captain) across all valid FPL 15-man squads.
   - Baseline to beat: **`984.0`** (`curr: 517.0`, `arch: 467.0`).
2. **Multi-Horizon Rank Agreement (`1-GW`, `3-GW`, `5-GW`):**
   - **Spearman Rank Correlation ($\rho$)** between `Final_Score` at GW $t$ and realized points over $t+1$, $t+1..t+3$, and $t+1..t+5$.
   - **Top-15 Mean Realized Points** at `1-GW`, `3-GW`, and `5-GW`.
   - Baseline to beat: `4.45 / 11.57 / 17.91` Top-15 pts and `0.4079 / 0.4856 / 0.4803` $\rho$.

A candidate is **rejected** if it improves `judge_walkforward.py` while degrading **3-GW or 5-GW Top-15 realized points**.

---

## 5. Execution Architecture

1. **Phase 1 — Feature & Horizon Audit (`scripts/auto_research_features.py`):**
   - Pre-compute clean multi-GW form windows (`lookback 1..4` + exponential decay) across all vaults in memory without mutating Layer-1 CSVs.
   - Run fast **Optuna / Sobol / evolutionary sweep** over the 8-dimensional search space on the Train split, logging Pareto-optimal candidates (Walk-Forward Points vs. 5-GW Spearman $\rho$).
2. **Phase 2 — `/forget-team` 4-Worktree Tournament:**
   - Launch a 4-agent parallel git-worktree amnesia tournament in Herdr against the Phase 1 Pareto frontier to discover **structural** formula improvements (e.g., non-linear form saturation, position-specific form weights, or interaction terms between `Adjusted_Form` and `fdr_multiplier`).
3. **Phase 3 — Epigenetic Distillation & Production Lock:**
   - Distill winning invariants into `config.yaml`, `grand_synthesis.py`, `chimera_pyomo_v2.py`, and `dashboard_export.py`.
   - Verify all locked Dan Luu test suites (`test_retrospective_lens.py`, `test_in_memory_solver.py`, `test_fdr_ranking.py`, `test_dashboard_export.py`), `ruff`, and `uv check` (`ty`).

---

## 6. Acceptance Criteria

- [ ] Holdout season **beats** Option A (`984.0` combined / `517.0` current) on `judge_walkforward.py`.
- [ ] Holdout season **beats or matches** Option A on **1-GW, 3-GW, and 5-GW** Top-15 realized points and Spearman $\rho$.
- [ ] Zero hardcoded player names, team names, or gameweek numbers in production scoring logic (`captaincy_tiers` either removed or empirically justified out-of-sample).
- [ ] `100%` pass rate on `unittest discover tests`, `ruff check`, `ruff format --check`, and `uv check` (`ty`).
