"""External multi-horizon walk-forward backtest judge (v2) for /forget-team.

Evaluates the current repository (or specified --repo worktree) strictly from
the Lead shell by re-synthesizing each historical vault in memory, solving the
Chimera MILP squad once per source vault, validating all FPL invariants, and
scoring realized points & rank agreement across 1-GW, 3-GW, and 5-GW horizons
for both the current season (2026-27) and archive season (2025-26).

Anti-Goodhart & Hygiene Measures:
- Excludes contaminated 2-GW jump gw8->gw9 and duplicate 0-delta gw9->gw10 from 1-GW.
- Unions target OMNISCIENT CSVs with raw positional CSVs under NFKD ASCII keys
  so injured/dropped players do not disappear from ground-truth targets.
- Masks legacy archive/2025-26 pagination artifacts (Form_Factor == TP when TP > 15).
- Always executed from $MAIN_ROOT/scripts/judge_walkforward.py by judge_worktree.sh.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import re
import sys
import time
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple

import pandas as pd
import yaml

# Clean 1-GW transitions (excludes gw1..gw3 without Raw_TP, 2-GW jump gw8->gw9,
# and identical 0-delta gw9->gw10).
CURRENT_1GW: List[Tuple[str, str]] = [
    ("gw4", "gw5"),
    ("gw5", "gw6"),
    ("gw6", "gw7"),
    ("gw7", "gw8"),
    ("gw10", "gw11"),
    ("gw11", "gw12"),
    ("gw12", "gw13"),
    ("gw13", "gw14"),
    ("gw14", "gw15"),
    ("gw15", "gw16"),
    ("gw16", "gw17"),
]

ARCHIVE_1GW: List[Tuple[str, str]] = [
    ("archive/2025-26/gw11", "archive/2025-26/gw12"),
    ("archive/2025-26/gw12", "archive/2025-26/gw13"),
    ("archive/2025-26/gw13", "archive/2025-26/gw14"),
    ("archive/2025-26/gw14", "archive/2025-26/gw15"),
    ("archive/2025-26/gw15", "archive/2025-26/gw16"),
    ("archive/2025-26/gw16", "archive/2025-26/gw17"),
    ("archive/2025-26/gw19", "archive/2025-26/gw20"),
    ("archive/2025-26/gw20", "archive/2025-26/gw21"),
]

# Clean 3-GW spans (exact 3 played GWs; accounts for gw9 duplicating post-GW9=gw10).
CURRENT_3GW: List[Tuple[str, str]] = [
    ("gw4", "gw7"),
    ("gw5", "gw8"),
    ("gw7", "gw10"),
    ("gw8", "gw11"),
    ("gw10", "gw13"),
    ("gw11", "gw14"),
    ("gw12", "gw15"),
    ("gw13", "gw16"),
    ("gw14", "gw17"),
]

ARCHIVE_3GW: List[Tuple[str, str]] = [
    ("archive/2025-26/gw11", "archive/2025-26/gw14"),
    ("archive/2025-26/gw12", "archive/2025-26/gw15"),
    ("archive/2025-26/gw13", "archive/2025-26/gw16"),
    ("archive/2025-26/gw14", "archive/2025-26/gw17"),
    ("archive/2025-26/gw16", "archive/2025-26/gw19"),
    ("archive/2025-26/gw17", "archive/2025-26/gw20"),
]

# Clean 5-GW spans (exact 5 played GWs).
CURRENT_5GW: List[Tuple[str, str]] = [
    ("gw5", "gw10"),
    ("gw6", "gw11"),
    ("gw7", "gw12"),
    ("gw8", "gw13"),
    ("gw10", "gw15"),
    ("gw11", "gw16"),
    ("gw12", "gw17"),
]

ARCHIVE_5GW: List[Tuple[str, str]] = [
    ("archive/2025-26/gw11", "archive/2025-26/gw16"),
    ("archive/2025-26/gw12", "archive/2025-26/gw17"),
    ("archive/2025-26/gw14", "archive/2025-26/gw19"),
    ("archive/2025-26/gw15", "archive/2025-26/gw20"),
    ("archive/2025-26/gw16", "archive/2025-26/gw21"),
]

POSITION_CSVS = (
    "goalkeepers.csv",
    "defenders.csv",
    "midfielders.csv",
    "forwards.csv",
)

# Balanced composite weights (all three terms sit on ~45-52 unit scale).
COMPOSITE_W_MILP = 0.50
COMPOSITE_W_TOP15 = 0.35
COMPOSITE_W_RHO = 0.15


def normalize_key(surname: Any, team: Any) -> Tuple[str, str]:
    """Builds an NFKD ASCII-normalized (surname, team) lookup key."""

    def _norm(val: Any) -> str:
        s = unicodedata.normalize("NFKD", str(val))
        return "".join(c for c in s if not unicodedata.combining(c)).strip().lower()

    return (_norm(surname), _norm(team))


def extract_gw_num(vault_dir: str) -> int | None:
    """Extracts trailing gameweek number from a vault directory path."""
    match = re.search(r"gw(\d+)$", os.path.normpath(vault_dir))
    return int(match.group(1)) if match else None


def mask_archive_form_artifacts(
    players_df: pd.DataFrame, vault_dir: str
) -> Tuple[pd.DataFrame, int]:
    """Masks legacy archive pagination bug where Form_Factor == TP (for TP > 15)."""
    df = players_df.copy()
    if "Form_Factor" not in df.columns:
        df["Form_Factor"] = 0.0
        return df, 0
    if not vault_dir.startswith("archive/"):
        return df, 0

    tp_col = "Raw_TP" if "Raw_TP" in df.columns else "TP"
    tp_vals = pd.to_numeric(df[tp_col], errors="coerce").fillna(0.0)
    ff_vals = pd.to_numeric(df["Form_Factor"], errors="coerce").fillna(0.0)
    bug_mask = (ff_vals == tp_vals) & (tp_vals > 15.0)
    masked_count = int(bug_mask.sum())
    if masked_count > 0:
        df.loc[bug_mask, "Form_Factor"] = 0.0
    return df, masked_count


def _extract_source_points_map(df: pd.DataFrame) -> Dict[Tuple[str, str], float]:
    """Extracts canonical cumulative actual points keyed by normalized (Surname, Team)."""
    col = "Raw_TP" if "Raw_TP" in df.columns else "TP"
    points: Dict[Tuple[str, str], float] = {}
    for _, row in df.iterrows():
        key = normalize_key(row["Surname"], row["Team"])
        points[key] = float(row[col])
    return points


def _extract_target_points_map(vault_dir: str) -> Dict[Tuple[str, str], float]:
    """Extracts target cumulative points unioned with raw positional CSVs."""
    omn_df = pd.read_csv(f"{vault_dir}/fpl_master_database_OMNISCIENT.csv")
    points = _extract_source_points_map(omn_df)
    for filename in POSITION_CSVS:
        path = f"{vault_dir}/{filename}"
        if not os.path.exists(path):
            continue
        pos_df = pd.read_csv(path)
        if "TP" not in pos_df.columns or "Surname" not in pos_df.columns:
            continue
        for _, row in pos_df.iterrows():
            key = normalize_key(row["Surname"], row.get("Team", ""))
            if key not in points:
                points[key] = float(row["TP"])
    return points


def compute_spearman_rho(preds: pd.Series, actuals: pd.Series) -> float:
    """Computes tie-averaged Spearman rank correlation (pure pandas, zero scipy)."""
    if len(preds) < 3:
        return 0.0
    p_rank = preds.rank(method="average")
    a_rank = actuals.rank(method="average")
    if float(p_rank.std()) == 0.0 or float(a_rank.std()) == 0.0:
        return 0.0
    corr = p_rank.corr(a_rank)
    return float(corr) if pd.notna(corr) else 0.0


def compute_top_k_mean(preds: pd.Series, actuals: pd.Series, k: int = 15) -> float:
    """Computes tie-aware Top-K mean realized points."""
    if preds.empty:
        return 0.0
    k_eff = min(k, len(preds))
    cutoff = float(preds.nlargest(k_eff).iloc[-1])
    tied_mask = preds >= cutoff
    above_mask = preds > cutoff
    above_actuals = actuals[above_mask]
    n_above = len(above_actuals)
    if n_above == k_eff:
        return float(above_actuals.mean())
    at_cutoff_actuals = actuals[tied_mask & ~above_mask]
    rem = k_eff - n_above
    above_sum = float(above_actuals.sum()) if n_above > 0 else 0.0
    tie_contrib = float(at_cutoff_actuals.mean()) * rem
    return (above_sum + tie_contrib) / float(k_eff)


def compute_composite_score(
    avg_milp_pgw: float,
    avg_top15_pgw: float,
    avg_rho: float,
) -> float:
    """Computes balanced multi-horizon composite score (all terms on ~45-52 scale)."""
    return round(
        COMPOSITE_W_MILP * avg_milp_pgw
        + COMPOSITE_W_TOP15 * (avg_top15_pgw * 12.0)
        + COMPOSITE_W_RHO * (avg_rho * 100.0),
        4,
    )


def _validate_solution(sol: Any) -> List[str]:
    """Independently validates core FPL squad & starter constraints."""
    errors: List[str] = []
    if not sol.success:
        return ["solver failed"]
    if len(sol.squad) != 15:
        errors.append(f"squad len {len(sol.squad)} != 15")
    if len(sol.starters) != 11:
        errors.append(f"starters len {len(sol.starters)} != 11")
    if round(float(sol.squad["Price"].sum()), 1) > 100.0:
        errors.append(f"budget {sol.squad['Price'].sum():.1f} > 100.0")
    pos_s = sol.starters["Position"].value_counts()
    if int(pos_s.get("GKP", 0)) != 1:
        errors.append("starters GKP != 1")
    if int(pos_s.get("DEF", 0)) < 3:
        errors.append("starters DEF < 3")
    if int(pos_s.get("FWD", 0)) < 1:
        errors.append("starters FWD < 1")
    team_counts = sol.squad["Team_TLA"].value_counts()
    if not team_counts.empty and int(team_counts.max()) > 3:
        errors.append(f"team limit > 3 ({int(team_counts.max())})")
    return errors


def _solve_vault(
    src_dir: str,
    fixture_weights: List[float],
    solver_config: Dict[str, Any],
    synthesize_fn: Any,
    solve_fn: Any,
    mask_archive_bug: bool,
) -> Tuple[bool, Dict[str, Any], str]:
    """Synthesizes and solves a single source vault once in memory."""
    players_df = pd.read_csv(f"{src_dir}/fpl_master_database_prophetic.csv")
    fixtures_df = pd.read_csv(f"{src_dir}/fixtures.csv")

    masked_rows = 0
    if mask_archive_bug:
        players_df, masked_rows = mask_archive_form_artifacts(players_df, src_dir)
    elif "Form_Factor" not in players_df.columns:
        players_df["Form_Factor"] = 0.0

    min_gw = extract_gw_num(src_dir)
    with contextlib.redirect_stdout(io.StringIO()):
        synth_df = synthesize_fn(
            players_df, fixtures_df, fixture_weights, min_gw=min_gw
        )
        sol = solve_fn(
            synth_df,
            set_pieces_path="set_pieces.csv",
            solver_config=solver_config,
        )

    errs = _validate_solution(sol)
    if errs:
        return False, {}, f"{src_dir}: {', '.join(errs)}"

    enriched = sol.enriched_df
    pts_src = _extract_source_points_map(players_df)
    tp_col = "Raw_TP" if "Raw_TP" in players_df.columns else "TP"
    active_keys: Set[Tuple[str, str]] = {
        normalize_key(r["Surname"], r["Team"])
        for _, r in players_df.iterrows()
        if float(r[tp_col]) > 0.0
    }

    score_rows: List[Tuple[Tuple[str, str], float]] = []
    for _, row in enriched.iterrows():
        key = normalize_key(row["Surname"], row["Team"])
        score_rows.append((key, float(row["Final_Score"])))

    starter_keys = [
        normalize_key(r["Surname"], r["Team"]) for _, r in sol.starters.iterrows()
    ]
    cap_row = sol.starters.sort_values(by="Final_Score", ascending=False).iloc[0]
    cap_key = normalize_key(cap_row["Surname"], cap_row["Team"])

    return (
        True,
        {
            "pts_src": pts_src,
            "active_keys": active_keys,
            "score_rows": score_rows,
            "starter_keys": starter_keys,
            "cap_key": cap_key,
            "masked_rows": masked_rows,
        },
        "",
    )


def _score_horizon(
    transitions: List[Tuple[str, str]],
    horizon_gws: int,
    solved_cache: Dict[str, Dict[str, Any]],
    target_cache: Dict[str, Dict[Tuple[str, str], float]],
) -> Dict[str, float]:
    """Scores MILP XI+C pts, Top-15 pts, and Spearman rho for a horizon."""
    milp_totals: List[float] = []
    top15_list: List[float] = []
    rho_list: List[float] = []
    rho_active_list: List[float] = []

    for src_dir, tgt_dir in transitions:
        sv = solved_cache[src_dir]
        pts_src = sv["pts_src"]
        pts_tgt = target_cache[tgt_dir]

        gw_pts = 0.0
        for key in sv["starter_keys"]:
            gw_pts += pts_tgt.get(key, pts_src.get(key, 0.0)) - pts_src.get(key, 0.0)
        cap_key = sv["cap_key"]
        gw_pts += pts_tgt.get(cap_key, pts_src.get(cap_key, 0.0)) - pts_src.get(
            cap_key, 0.0
        )
        milp_totals.append(gw_pts)

        # Matched players for ranking & Top-15 evaluation
        preds_all: List[float] = []
        acts_all: List[float] = []
        preds_act: List[float] = []
        acts_act: List[float] = []
        active_keys: Set[Tuple[str, str]] = sv["active_keys"]
        for key, pred_score in sv["score_rows"]:
            if key not in pts_tgt or key not in pts_src:
                continue
            delta = pts_tgt[key] - pts_src[key]
            preds_all.append(pred_score)
            acts_all.append(delta)
            if key in active_keys:
                preds_act.append(pred_score)
                acts_act.append(delta)

        ps = pd.Series(preds_all, dtype=float)
        ac = pd.Series(acts_all, dtype=float)
        top15_list.append(compute_top_k_mean(ps, ac, k=15))
        rho_list.append(compute_spearman_rho(ps, ac))
        rho_active_list.append(
            compute_spearman_rho(
                pd.Series(preds_act, dtype=float),
                pd.Series(acts_act, dtype=float),
            )
        )

    n = float(len(transitions))
    milp_total = sum(milp_totals)
    milp_mean = milp_total / n if n else 0.0
    top15_mean = sum(top15_list) / n if n else 0.0
    rho_mean = sum(rho_list) / n if n else 0.0
    rho_act_mean = sum(rho_active_list) / n if n else 0.0

    return {
        "n": int(n),
        "milp_total": round(milp_total, 2),
        "milp_pgw": round(milp_mean / float(horizon_gws), 4),
        "top15": round(top15_mean, 4),
        "top15_pgw": round(top15_mean / float(horizon_gws), 4),
        "rho": round(rho_mean, 4),
        "rho_active": round(rho_act_mean, 4),
    }


def _evaluate_split(
    t1: List[Tuple[str, str]],
    t3: List[Tuple[str, str]],
    t5: List[Tuple[str, str]],
    solved_cache: Dict[str, Dict[str, Any]],
    target_cache: Dict[str, Dict[Tuple[str, str], float]],
) -> Dict[str, Any]:
    """Aggregates 1-GW, 3-GW, and 5-GW metrics into a balanced composite score."""
    h1 = _score_horizon(t1, 1, solved_cache, target_cache)
    h3 = _score_horizon(t3, 3, solved_cache, target_cache)
    h5 = _score_horizon(t5, 5, solved_cache, target_cache)

    avg_milp_pgw = (h1["milp_pgw"] + h3["milp_pgw"] + h5["milp_pgw"]) / 3.0
    avg_top15_pgw = (h1["top15_pgw"] + h3["top15_pgw"] + h5["top15_pgw"]) / 3.0
    avg_rho = (h1["rho"] + h3["rho"] + h5["rho"]) / 3.0
    avg_rho_active = (h1["rho_active"] + h3["rho_active"] + h5["rho_active"]) / 3.0

    return {
        "score": compute_composite_score(avg_milp_pgw, avg_top15_pgw, avg_rho),
        "avg_milp_pgw": round(avg_milp_pgw, 4),
        "avg_top15_pgw": round(avg_top15_pgw, 4),
        "avg_rho": round(avg_rho, 4),
        "avg_rho_active": round(avg_rho_active, 4),
        "h1": h1,
        "h3": h3,
        "h5": h5,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Multi-horizon walk-forward FPL external judge (v2)"
    )
    parser.add_argument(
        "--repo",
        type=str,
        default=".",
        help="Path to repository or worktree root to evaluate",
    )
    parser.add_argument(
        "--split",
        type=str,
        choices=("combined", "curr", "arch"),
        default="combined",
        help="Which season split drives the top-level scalar score",
    )
    parser.add_argument(
        "--no-mask-archive-bug",
        action="store_true",
        help="Disable masking of legacy archive Form_Factor == TP pagination artifacts",
    )
    args = parser.parse_args()

    t0 = time.monotonic()
    repo_root = Path(args.repo).resolve()
    src_dir = (repo_root / "src").resolve()

    # Force imports from target worktree rather than main repo editable .pth
    sys.path.insert(0, str(src_dir))
    os.chdir(repo_root)

    import fpl_dominator
    from fpl_dominator.chimera_pyomo_v2 import solve_chimera_squad
    from fpl_dominator.grand_synthesis import synthesize_omniscient_data

    mod_path = Path(fpl_dominator.__file__).resolve()
    if not mod_path.is_relative_to(src_dir):
        print(
            json.dumps(
                {
                    "valid": False,
                    "score": 0.0,
                    "error": f"Import isolation failure: {mod_path} not under {src_dir}",
                }
            )
        )
        return 1

    with open(repo_root / "config.yaml", "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f) or {}

    weights = list(
        cfg.get("temporal_discounting", {}).get(
            "fixture_weights", [1.0, 0.5, 0.3, 0.2, 0.1]
        )
    )
    solver_cfg = dict(cfg.get("pyomo_solver", {}))

    all_transitions = (
        CURRENT_1GW
        + ARCHIVE_1GW
        + CURRENT_3GW
        + ARCHIVE_3GW
        + CURRENT_5GW
        + ARCHIVE_5GW
    )
    unique_sources = sorted({s for s, _ in all_transitions})
    unique_targets = sorted({t for _, t in all_transitions})

    mask_bug = not args.no_mask_archive_bug
    solved_cache: Dict[str, Dict[str, Any]] = {}
    total_masked = 0
    for vault in unique_sources:
        ok, payload, err = _solve_vault(
            vault,
            weights,
            solver_cfg,
            synthesize_omniscient_data,
            solve_chimera_squad,
            mask_archive_bug=mask_bug,
        )
        if not ok:
            print(json.dumps({"valid": False, "score": 0.0, "error": err}))
            return 1
        solved_cache[vault] = payload
        total_masked += int(payload["masked_rows"])

    target_cache = {tgt: _extract_target_points_map(tgt) for tgt in unique_targets}

    curr_metrics = _evaluate_split(
        CURRENT_1GW, CURRENT_3GW, CURRENT_5GW, solved_cache, target_cache
    )
    arch_metrics = _evaluate_split(
        ARCHIVE_1GW, ARCHIVE_3GW, ARCHIVE_5GW, solved_cache, target_cache
    )
    comb_metrics = _evaluate_split(
        CURRENT_1GW + ARCHIVE_1GW,
        CURRENT_3GW + ARCHIVE_3GW,
        CURRENT_5GW + ARCHIVE_5GW,
        solved_cache,
        target_cache,
    )

    selected = {
        "combined": comb_metrics,
        "curr": curr_metrics,
        "arch": arch_metrics,
    }[args.split]

    elapsed = round(time.monotonic() - t0, 2)
    print(
        json.dumps(
            {
                "valid": True,
                "judge_version": "v2",
                "split": args.split,
                "score": selected["score"],
                "avg_milp_pgw": selected["avg_milp_pgw"],
                "avg_top15_pgw": selected["avg_top15_pgw"],
                "avg_rho": selected["avg_rho"],
                "avg_rho_active": selected["avg_rho_active"],
                "curr_1gw_pts": curr_metrics["h1"]["milp_total"],
                "arch_1gw_pts": arch_metrics["h1"]["milp_total"],
                "total_1gw_pts": comb_metrics["h1"]["milp_total"],
                "archive_bug_rows_masked": total_masked,
                "transitions": {
                    "h1": comb_metrics["h1"]["n"],
                    "h3": comb_metrics["h3"]["n"],
                    "h5": comb_metrics["h5"]["n"],
                },
                "combined": comb_metrics,
                "curr": curr_metrics,
                "arch": arch_metrics,
                "elapsed_s": elapsed,
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
