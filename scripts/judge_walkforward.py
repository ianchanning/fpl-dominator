"""External walk-forward backtest judge for /forget-team tournaments.

Evaluates the current repository (or specified --repo worktree) by re-synthesizing
each historical vault from prophetic + fixtures inputs in memory, solving the
Chimera MILP squad, validating FPL invariants, and scoring realized next-GW
points (including 2x Captain) across clean 1-GW transitions.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import pandas as pd
import yaml

# Clean 1-GW transitions: (source_dir, next_dir, points_col_hint)
# Excludes gw1..gw3 (no Raw_TP) and gw9->gw10 (identical 0.0 delta across 240 players).
CURRENT_TRANSITIONS: List[Tuple[str, str]] = [
    ("gw4", "gw5"),
    ("gw5", "gw6"),
    ("gw6", "gw7"),
    ("gw7", "gw8"),
    ("gw8", "gw9"),
    ("gw10", "gw11"),
    ("gw11", "gw12"),
    ("gw12", "gw13"),
    ("gw13", "gw14"),
]

# Archive 2025-26 consecutive 1-GW transitions with OMNISCIENT snapshots.
ARCHIVE_TRANSITIONS: List[Tuple[str, str]] = [
    ("archive/2025-26/gw11", "archive/2025-26/gw12"),
    ("archive/2025-26/gw12", "archive/2025-26/gw13"),
    ("archive/2025-26/gw13", "archive/2025-26/gw14"),
    ("archive/2025-26/gw14", "archive/2025-26/gw15"),
    ("archive/2025-26/gw15", "archive/2025-26/gw16"),
    ("archive/2025-26/gw16", "archive/2025-26/gw17"),
    ("archive/2025-26/gw19", "archive/2025-26/gw20"),
    ("archive/2025-26/gw20", "archive/2025-26/gw21"),
]


def _extract_points_map(df: pd.DataFrame) -> Dict[Tuple[str, str], float]:
    """Extracts canonical cumulative actual points keyed by (Surname, Team)."""
    col = "Raw_TP" if "Raw_TP" in df.columns else "TP"
    points: Dict[Tuple[str, str], float] = {}
    for _, row in df.iterrows():
        key = (str(row["Surname"]).strip(), str(row["Team"]).strip())
        points[key] = float(row[col])
    return points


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


def _evaluate_group(
    transitions: List[Tuple[str, str]],
    fixture_weights: List[float],
    solver_config: Dict[str, Any],
    synthesize_fn: Any,
    solve_fn: Any,
) -> Tuple[bool, float, List[str]]:
    """Evaluates a list of (src_dir, next_dir) transitions."""
    total_pts = 0.0
    errors: List[str] = []

    for src_dir, next_dir in transitions:
        players_df = pd.read_csv(f"{src_dir}/fpl_master_database_prophetic.csv")
        fixtures_df = pd.read_csv(f"{src_dir}/fixtures.csv")
        next_df = pd.read_csv(f"{next_dir}/fpl_master_database_OMNISCIENT.csv")

        if "Form_Factor" not in players_df.columns:
            players_df["Form_Factor"] = 0.0

        with contextlib.redirect_stdout(io.StringIO()):
            gw_match = src_dir.rstrip("/").split("gw")[-1]
            min_gw = int(gw_match) if gw_match.isdigit() else None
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
            errors.append(f"{src_dir}->{next_dir}: {', '.join(errs)}")
            return False, 0.0, errors

        pts_curr = _extract_points_map(players_df)
        pts_next = _extract_points_map(next_df)

        gw_pts = 0.0
        for _, row in sol.starters.iterrows():
            key = (str(row["Surname"]).strip(), str(row["Team"]).strip())
            delta = pts_next.get(key, pts_curr.get(key, 0.0)) - pts_curr.get(key, 0.0)
            gw_pts += delta

        # Captain bonus (2x total = +1x extra on highest Final_Score starter)
        cap_row = sol.starters.sort_values(by="Final_Score", ascending=False).iloc[0]
        cap_key = (str(cap_row["Surname"]).strip(), str(cap_row["Team"]).strip())
        cap_delta = pts_next.get(cap_key, pts_curr.get(cap_key, 0.0)) - pts_curr.get(
            cap_key, 0.0
        )
        gw_pts += cap_delta

        total_pts += gw_pts

    return True, round(total_pts, 2), errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Walk-forward FPL external judge")
    parser.add_argument(
        "--repo",
        type=str,
        default=".",
        help="Path to repository or worktree root to evaluate",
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

    ok_curr, curr_pts, errs_curr = _evaluate_group(
        CURRENT_TRANSITIONS,
        weights,
        solver_cfg,
        synthesize_omniscient_data,
        solve_chimera_squad,
    )
    if not ok_curr:
        print(
            json.dumps(
                {
                    "valid": False,
                    "score": 0.0,
                    "error": "; ".join(errs_curr),
                }
            )
        )
        return 1

    ok_arch, arch_pts, errs_arch = _evaluate_group(
        ARCHIVE_TRANSITIONS,
        weights,
        solver_cfg,
        synthesize_omniscient_data,
        solve_chimera_squad,
    )
    if not ok_arch:
        print(
            json.dumps(
                {
                    "valid": False,
                    "score": 0.0,
                    "error": "; ".join(errs_arch),
                }
            )
        )
        return 1

    total_score = round(curr_pts + arch_pts, 2)
    elapsed = round(time.monotonic() - t0, 2)
    print(
        json.dumps(
            {
                "valid": True,
                "score": total_score,
                "curr_pts": curr_pts,
                "arch_pts": arch_pts,
                "transitions": len(CURRENT_TRANSITIONS) + len(ARCHIVE_TRANSITIONS),
                "elapsed_s": elapsed,
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
