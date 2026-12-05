# Evidence.dev + DuckDB Dashboard Tracer Bullet Architecture

## 1. The Sovereign Law

**Compile heterogeneous gameweek vaults, Markdown prophecies, Scenario Forge matrices, and live `config.yaml` hyperparameters into typed, normalized CSV tables via Python (`bamf dashboard`), then let Evidence.dev v40 (`@evidence-dev/csv` / `@evidence-dev/duckdb`) compile them into static Parquet + DuckDB-WASM bundles deployed zero-backend on GitHub Pages — never glob raw heterogeneous `gw*/` CSVs directly from SQL and never duplicate optimization math inside presentation templates.**

---

## 2. The Formulation & Trigger Context

As the BAMF Dominator vault archive expanded across `gw1`–`gw14`, visualizing weekly prophecies, Value Pareto Frontiers, exact Chimera V3 score decompositions, bifurcated 5-GW fixtures, Scenario Forge stability, and multi-GW walk-forward alpha faced three structural hazards:

1. **Multi-Era Schema Drift:** Early vaults (`gw1`–`gw3`) lack `Raw_TP`, `Adjusted_Form`, `Form_Efficiency`, and `Form_Status`; `gw4`–`gw5` and `gw6`–`gw7` shift column order and use legacy divisor scoring (`Final_Score ~ 0.08–0.36`); `gw8`–`gw14` use the decoupled Chimera V3 Sovereign Trinity scale (`Final_Score ~ 90–135`).
2. **Non-Tabular Strategic Artifacts:** Core MILP outputs (`squad_prophecy.md`) and temporal sensitivity matrices (`scenario_forge.md`) are structured Markdown documents, invisible to raw CSV globs.
3. **Zero-Server Static Hosting Requirement:** Evidence Studio 0.9+ moved toward server-side `evidence serve` and cloud login, whereas `@evidence-dev/evidence` v40 + `@evidence-dev/csv` (backed by `@duckdb/node-api`) compiles pure static HTML/JS/Parquet + browser DuckDB-WASM with zero login, zero server, and native GitHub Pages deployment.

---

## 3. Dynamic Chaos vs. Typed Mathematical Truth

| Dimension | Fragile Ad-Hoc Dashboarding (❌) | Typed Evidence + DuckDB Architecture (✅) |
| :--- | :--- | :--- |
| **Data Ingestion** | Direct SQL glob over `gw*/FINAL_v5.csv` — explodes on missing columns (`Form_Status`, `Raw_TP`) and ignores `.md` artifacts. | **Python Export Boundary (`dashboard_export.py`):** Normalizes all `gw1..gwN` CSVs + `.md` prophecies/forge reports + `config.yaml` into 10 typed tables under `dashboard/sources/fpl/`. |
| **Score Decomposition** | Hardcoded reverse-engineered formulas in JS/SQL that drift from `chimera_pyomo_v2.py` (e.g. legacy divisor polarity). | **DRY Python Reuse:** Calls `compute_positional_fdr_multiplier` directly with unrounded `Effective_FDR_Horizon_5GW` (`max residual == 0.0000`). |
| **Pareto Value Frontier** | Ad-hoc visual trendlines or unverified client loops. | **Exact Skyline Flagging + Dan Luu Brute-Force Dominance Oracle** (`test_dashboard_export.py`) guaranteeing zero false positives/negatives. |
| **Evidence SSR Queries** | Unchained bare table names (`from active_gw`) or unguarded `${inputs.gw.value}` breaking SvelteKit static prerender. | **Chained `${query_name}` + Defensive `CASE` Defaults** resolving dynamically to `fpl.config_meta.latest_gw_label` (zero hardcoded GW numbers). |
| **Visual Rendering** | Static PNG charts requiring local Matplotlib scripts. | **Interactive SVG ECharts + DuckDB-WASM** across 7 pages with Light-first reactive theme, perceptually uniform **Viridis** scales (Empirical Quantile vs. Symmetric `1000–1400` toggle for skewed FDR), and hover X-ray tooltips. |

---

## 4. The Pattern (❌ WRONG vs. ✅ RIGHT)

### ❌ WRONG: Raw Multi-GW Glob & Unguarded SSR Inputs

```sql
-- FAILS on gw1..gw3 (missing Form_Status/Raw_TP) and crashes SSR when dropdown is unhydrated
SELECT * FROM read_csv('gw*/fpl_master_database_FINAL_v5.csv')
WHERE gw = ${inputs.gw.value}
```

### ✅ RIGHT: Normalized Export + Defensive DuckDB-WASM SQL + Custom SVG ECharts

```bash
# 1. Export all 10 normalized DuckDB tables (reusing live config.yaml & grand_synthesis.py)
uv run bamf dashboard

# 2. Ingest into Parquet via DuckDB & build strict static bundle
cd dashboard && npm run sources && npm run build:strict
```

```sql
-- Resilient against SSR hydration and zero hardcoded gameweek numbers
select *
from fpl.players
where gw_label = case
    when '${inputs.gw.value}' in ('', 'undefined', 'null', '%')
    then (select latest_gw_label from fpl.config_meta)
    else '${inputs.gw.value}'
  end
  and tp > 0
order by final_score desc
```

---

## 5. CI/CD Deployment Protocol

- `.github/workflows/dashboard_pages.yml` triggers automatically on:
  1. `push` to `master` touching `gw*/**`, `config.yaml`, `set_pieces.csv`, `dashboard/**`, or `dashboard_export.py` (local `bamf finalize` + `bamf forge` + `git push`).
  2. `workflow_run` completion of `Automated Gameweek Data Ingest (RFC-012)` (`fpl_data_ingest.yml`).
  3. Manual `workflow_dispatch`.
- Dynamically injects `deployment.basePath: "/fpl-dominator"` during CI build while keeping `basePath: ""` in git for clean local `npm run dev` at `http://localhost:3000/`.
- Related: [[The-Chimera-Optimization-Engine]], [[concepts/The-Scenario-Forge]], [[concepts/The-Retrospective-Lens-and-Contextual-Form]], [[concepts/Automated-Data-Ingestion-and-Contract-Oracle]].
