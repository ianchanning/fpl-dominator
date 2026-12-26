"""Normalized analytics data exporter for the Evidence.dev + DuckDB dashboard.

Transforms heterogeneous gameweek vaults (gw1..gwN), Markdown prophecies,
Scenario Forge matrices, and config.yaml hyperparameters into clean,
typed CSV tables under ``dashboard/sources/fpl/`` for zero-backend
DuckDB-WASM querying and static site generation.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path
from typing import Any, Mapping

import numpy as np
import pandas as pd
import yaml

from fpl_dominator.chimera_pyomo_v2 import sanitize_name
from fpl_dominator.grand_synthesis import (
    DEFAULT_FDR_RANK_CENTER,
    DEFAULT_FDR_RANK_SCALE,
    DEFAULT_FDR_RANKING_MODE,
    TEAM_NAME_TO_TLA,
    apply_fixture_fdr_ranking,
    compute_positional_fdr_multiplier,
    extract_fdr_ranking_params,
)
from fpl_dominator.wildcard_evaluator import calculate_squad_divergence

POS_ORDER: dict[str, int] = {"GKP": 0, "DEF": 1, "MID": 2, "FWD": 3}

CLASS_NORMALIZATION: dict[str, str] = {
    "IMMORTAL": "IMMORTAL",
    "HORIZON": "HORIZON",
    "HORIZON-DEPENDENT": "HORIZON",
    "PUNT": "PUNT",
    "PURE PUNT": "PUNT",
    "FRINGE": "FRINGE",
    "FRINGE / VOLATILE": "FRINGE",
    "ROBUST": "ROBUST",
    "UNSELECTED": "UNSELECTED",
}

CLASS_ORDER: dict[str, int] = {
    "IMMORTAL": 0,
    "ROBUST": 1,
    "HORIZON": 2,
    "PUNT": 3,
    "FRINGE": 4,
    "UNSELECTED": 5,
}

BADGE_TO_STATE: dict[str, int] = {
    ".": 0,
    "[b]": 1,
    "[X]*": 2,
    "[X]": 3,
}


@dataclass(frozen=True)
class DashboardExportResult:
    """Summary of exported tables and gameweeks processed."""

    output_dir: Path
    gameweeks: list[int]
    latest_gw: int
    row_counts: dict[str, int]


def _get_float(config: Mapping[str, object], key: str, default: float) -> float:
    """Safely extracts a float value from config with defensive validation."""
    val = config.get(key, default)
    if isinstance(val, (int, float, str)):
        try:
            return float(val)
        except ValueError:
            return default
    return default


def _get_int(config: Mapping[str, object], key: str, default: int) -> int:
    """Safely extracts an int value from config with defensive validation."""
    val = config.get(key, default)
    if isinstance(val, (int, float, str)):
        try:
            return int(val)
        except ValueError:
            return default
    return default


def _load_master_config(repo_root: Path) -> dict[str, Any]:
    """Loads config.yaml with safe defaults."""
    cfg_path = repo_root / "config.yaml"
    if not cfg_path.exists():
        return {}
    with cfg_path.open("r", encoding="utf-8") as handle:
        loaded = yaml.safe_load(handle)
    return loaded if isinstance(loaded, dict) else {}


def discover_gw_dirs(repo_root: Path) -> list[tuple[int, Path]]:
    """Discovers active gw* vault directories sorted numerically by GW."""
    found: list[tuple[int, Path]] = []
    for entry in repo_root.iterdir():
        if not entry.is_dir():
            continue
        match = re.fullmatch(r"gw(\d+)", entry.name)
        if not match:
            continue
        if (entry / "fpl_master_database_FINAL_v5.csv").exists():
            found.append((int(match.group(1)), entry))
    found.sort(key=lambda item: item[0])
    return found


def _safe_numeric(df: pd.DataFrame, col: str, default: float = 0.0) -> pd.Series:
    """Extracts numeric Series with fallback if a legacy vault lacks the column."""
    if col not in df.columns:
        return pd.Series(default, index=df.index, dtype=float)
    return pd.to_numeric(df[col], errors="coerce").fillna(default).astype(float)


def _safe_str(df: pd.DataFrame, col: str, default: str = "") -> pd.Series:
    """Extracts string Series with fallback if a legacy vault lacks the column."""
    if col not in df.columns:
        return pd.Series(default, index=df.index, dtype=str)
    return df[col].fillna(default).astype(str).str.strip()


def compute_pareto_frontier(df: pd.DataFrame) -> pd.DataFrame:
    """Marks non-dominated (Price ASC, Final_Score DESC) value frontier per position.

    Only active scorers (tp > 0 and final_score > 0) can anchor the frontier.
    For every player, computes the highest Final_Score achievable at or below
    their Price within the same position, and their gap to that frontier.
    """
    out = df.copy()
    out["is_pareto_frontier"] = False
    out["pareto_order"] = 0
    out["pareto_frontier_score"] = 0.0
    out["pareto_gap"] = 0.0

    for pos, group in out.groupby("position"):
        active = group[(group["tp"] > 0) & (group["final_score"] > 0)].sort_values(
            by=["price", "final_score"], ascending=[True, False]
        )
        if active.empty:
            continue

        frontier_prices: list[float] = []
        frontier_scores: list[float] = []
        running_max = -1.0
        order_idx = 0

        for idx, row in active.iterrows():
            score = float(row["final_score"])
            price = float(row["price"])
            if score > running_max + 1e-9:
                order_idx += 1
                out.at[idx, "is_pareto_frontier"] = True
                out.at[idx, "pareto_order"] = order_idx
                running_max = score
                frontier_prices.append(price)
                frontier_scores.append(score)

        # Compute frontier benchmark score at <= player's price for every row in position
        for idx, row in group.iterrows():
            price = float(row["price"])
            score = float(row["final_score"])
            bench_score = 0.0
            for fp, fs in zip(frontier_prices, frontier_scores):
                if fp <= price + 1e-9:
                    bench_score = fs
                else:
                    break
            out.at[idx, "pareto_frontier_score"] = round(bench_score, 4)
            out.at[idx, "pareto_gap"] = round(max(0.0, bench_score - score), 4)

    return out


def parse_prophecy_markdown(
    path: Path, players_df: pd.DataFrame
) -> dict[str, Any] | None:
    """Parses squad_prophecy.md into resolved Starting XI, Bench, and KPIs."""
    if not path.exists():
        return None

    txt = path.read_text(encoding="utf-8", errors="ignore")
    xi_match = re.search(r"--- STARTING XI.*?---\s*\n(.*?)\n\s*--- BENCH", txt, re.S)
    bench_match = re.search(r"--- BENCH.*?---\s*\n(.*?)\n\s*-{5,}", txt, re.S)

    lookup: dict[tuple[str, str], pd.Series] = {}
    for _, r in players_df.iterrows():
        key = re.sub(r"\s+", " ", f"{r['surname']} {r['team']}").strip().lower()
        lookup[(key, str(r["position"]))] = r

    def _parse_block(block: str) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        lines = [ln.strip() for ln in block.strip().splitlines() if ln.strip()]
        for ln in lines[1:]:
            m = re.match(
                r"^(.+?)\s+(GKP|DEF|MID|FWD)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)$",
                ln,
            )
            if not m:
                continue
            left_raw, pos, price_s, score_s, fdr_s = m.groups()
            norm_key = re.sub(r"\s+", " ", left_raw).strip().lower()
            matched = lookup.get((norm_key, pos))
            if matched is not None:
                rows.append(
                    {
                        "surname": str(matched["surname"]),
                        "team": str(matched["team"]),
                        "team_tla": str(matched["team_tla"]),
                        "position": pos,
                        "price": float(matched["price"]),
                        "final_score": float(matched["final_score"]),
                        "effective_fdr_5gw": float(matched["effective_fdr_5gw"]),
                    }
                )
            else:
                parts = left_raw.strip().split()
                rows.append(
                    {
                        "surname": parts[0] if parts else left_raw.strip(),
                        "team": " ".join(parts[1:]) if len(parts) > 1 else "",
                        "team_tla": "",
                        "position": pos,
                        "price": float(price_s),
                        "final_score": float(score_s),
                        "effective_fdr_5gw": float(fdr_s),
                    }
                )
        return rows

    xi_rows = _parse_block(xi_match.group(1)) if xi_match else []
    bench_rows = _parse_block(bench_match.group(1)) if bench_match else []

    m_cost = re.search(r"Total Squad Cost:\s*£([\d.]+)m", txt)
    m_score = re.search(r"Projected Starting Score:\s*([\d.]+)", txt)
    m_itb = re.search(r"Money in the Bank:\s*£([\d.]+)m", txt)

    xi_df = pd.DataFrame(xi_rows)
    bench_df = pd.DataFrame(bench_rows)

    formation = "0–0–0"
    if not xi_df.empty:
        vc = xi_df["position"].value_counts()
        formation = (
            f"{int(vc.get('DEF', 0))}–{int(vc.get('MID', 0))}–{int(vc.get('FWD', 0))}"
        )

    return {
        "xi": xi_df,
        "bench": bench_df,
        "formation": formation,
        "total_cost": float(m_cost.group(1)) if m_cost else 0.0,
        "proj_score": float(m_score.group(1)) if m_score else 0.0,
        "itb": float(m_itb.group(1)) if m_itb else 0.0,
    }


def parse_scenario_forge_markdown(
    path: Path,
    gw: int,
    team_tla_map: Mapping[str, str],
    owned_keys: set[tuple[str, str]],
    prophecy_xi_keys: set[tuple[str, str]],
) -> list[dict[str, Any]]:
    """Parses scenario_forge.md into normalized long-format rows."""
    if not path.exists():
        return []

    txt = path.read_text(encoding="utf-8", errors="ignore")
    lines = [ln.strip() for ln in txt.splitlines()]
    table_lines = [ln for ln in lines if ln.startswith("|") and ln.endswith("|")]
    if len(table_lines) < 3:
        return []

    headers = [c.strip() for c in table_lines[0].strip("|").split("|")]
    fixed_cols = {
        "Surname",
        "Position",
        "Team",
        "Price",
        "Robustness",
        "Classification",
    }
    scenario_cols = [h for h in headers if h not in fixed_cols]
    if not scenario_cols:
        return []

    records: list[dict[str, Any]] = []
    for ln in table_lines[2:]:
        cells = [c.strip() for c in ln.strip("|").split("|")]
        if len(cells) != len(headers):
            continue
        row = dict(zip(headers, cells))
        surname = row.get("Surname", "").strip()
        position = row.get("Position", "").strip()
        team = row.get("Team", "").strip()
        team_tla = team_tla_map.get(team, TEAM_NAME_TO_TLA.get(team, team[:3].upper()))
        try:
            price = float(row.get("Price", "0"))
        except ValueError:
            price = 0.0
        rob_raw = row.get("Robustness", "0").rstrip("%").strip()
        try:
            robustness_pct = int(float(rob_raw))
        except ValueError:
            robustness_pct = 0

        raw_cls = row.get("Classification", "UNSELECTED").strip().upper()
        classification = CLASS_NORMALIZATION.get(raw_cls, raw_cls)
        class_order = CLASS_ORDER.get(classification, 9)
        player_key = (sanitize_name(surname), position)

        for sc_idx, sc_name in enumerate(scenario_cols, start=1):
            badge = row.get(sc_name, ".").strip()
            state_code = BADGE_TO_STATE.get(badge, 0)
            records.append(
                {
                    "gw": gw,
                    "gw_label": f"GW{gw}",
                    "surname": surname,
                    "position": position,
                    "pos_order": POS_ORDER.get(position, 9),
                    "team": team,
                    "team_tla": team_tla,
                    "price": round(price, 1),
                    "scenario_name": sc_name,
                    "scenario_order": sc_idx,
                    "cell_badge": badge,
                    "state_code": state_code,
                    "robustness_pct": robustness_pct,
                    "classification": classification,
                    "class_order": class_order,
                    "is_owned": player_key in owned_keys,
                    "in_prophecy_xi": player_key in prophecy_xi_keys,
                }
            )
    return records


def resolve_current_squad_best_xi(
    squad_df: pd.DataFrame, players_df: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame, str, pd.DataFrame]:
    """Joins current squad.csv to player master DB and selects optimal valid FPL XI."""
    if squad_df.empty:
        return pd.DataFrame(), pd.DataFrame(), "0–0–0", pd.DataFrame()
    sq = squad_df.copy()
    sq["match_key"] = sq["Surname"].astype(str).apply(sanitize_name)
    sq["team_norm"] = sq["Team"].astype(str).str.strip()
    sq["position"] = sq["Position"].astype(str).str.strip()

    p = players_df.copy()
    p["match_key"] = p["surname"].astype(str).apply(sanitize_name)

    # First match on (match_key, team, position), fallback to (match_key, position)
    exact_map: dict[tuple[str, str, str], pd.Series] = {}
    pos_map: dict[tuple[str, str], pd.Series] = {}
    for _, pr in p.iterrows():
        mk = str(pr["match_key"])
        tm = str(pr["team"]).strip()
        pos = str(pr["position"]).strip()
        exact_map[(mk, tm, pos)] = pr
        if (mk, pos) not in pos_map:
            pos_map[(mk, pos)] = pr

    merged_rows: list[dict[str, Any]] = []
    for _, sr in sq.iterrows():
        mk = str(sr["match_key"])
        tm = str(sr["team_norm"])
        pos = str(sr["position"])
        matched = exact_map.get((mk, tm, pos))
        if matched is None:
            matched = pos_map.get((mk, pos))
        cp = float(pd.to_numeric(sr.get("CP", 0.0), errors="coerce") or 0.0)
        sp = float(pd.to_numeric(sr.get("SP", 0.0), errors="coerce") or 0.0)
        pp_buy = float(pd.to_numeric(sr.get("PP", 0.0), errors="coerce") or 0.0)
        status = str(sr.get("Status", "OK")).strip() or "OK"
        tla = (
            str(matched["team_tla"])
            if matched is not None
            else TEAM_NAME_TO_TLA.get(tm, tm[:3].upper())
        )
        final_score = float(matched["final_score"]) if matched is not None else 0.0
        eff_fdr = float(matched["effective_fdr_5gw"]) if matched is not None else 0.0
        merged_rows.append(
            {
                "surname": str(matched["surname"])
                if matched is not None
                else str(sr["Surname"]).strip(),
                "team": str(matched["team"]) if matched is not None else tm,
                "team_tla": tla,
                "position": pos,
                "cp": cp,
                "sp": sp,
                "pp_buy": pp_buy,
                "status": status,
                "final_score": final_score,
                "effective_fdr_5gw": eff_fdr,
                "match_key": mk,
            }
        )

    merged = pd.DataFrame(merged_rows)
    if merged.empty:
        return pd.DataFrame(), pd.DataFrame(), "0–0–0", merged

    gkps = merged[merged["position"] == "GKP"].index.tolist()
    defs = merged[merged["position"] == "DEF"].index.tolist()
    mids = merged[merged["position"] == "MID"].index.tolist()
    fwds = merged[merged["position"] == "FWD"].index.tolist()

    best_score = -1.0
    best_idxs: list[int] | None = None
    best_form = "0–0–0"

    for n_d in range(3, min(5, len(defs)) + 1):
        for n_m in range(2, min(5, len(mids)) + 1):
            n_f = 10 - n_d - n_m
            if 1 <= n_f <= min(3, len(fwds)) and len(gkps) >= 1:
                for g in combinations(gkps, 1):
                    for d in combinations(defs, n_d):
                        for m in combinations(mids, n_m):
                            for f in combinations(fwds, n_f):
                                idxs = list(g + d + m + f)
                                sc = float(merged.loc[idxs, "final_score"].sum())
                                if sc > best_score:
                                    best_score = sc
                                    best_idxs = idxs
                                    best_form = f"{n_d}–{n_m}–{n_f}"

    if best_idxs is None:
        return pd.DataFrame(), merged.copy(), "0–0–0", merged

    xi = merged.loc[best_idxs].copy()
    bench = merged.drop(index=best_idxs).copy()
    return xi, bench, best_form, merged


def pair_xi_slots(
    gw: int,
    cur_xi: pd.DataFrame,
    opt_xi: pd.DataFrame,
    forge_lookup: Mapping[tuple[str, str], tuple[str, int]],
) -> list[dict[str, Any]]:
    """Pairs Current Best Valid XI against Prophecy XI slot-by-slot."""
    if cur_xi.empty or opt_xi.empty:
        return []

    cur = cur_xi.copy()
    opt = opt_xi.copy()
    cur["_ord"] = cur["position"].map(POS_ORDER).fillna(9)
    opt["_ord"] = opt["position"].map(POS_ORDER).fillna(9)
    cur["_mk"] = cur["surname"].astype(str).apply(sanitize_name)
    opt["_mk"] = opt["surname"].astype(str).apply(sanitize_name)
    cur = cur.sort_values(["_ord", "final_score"], ascending=[True, False]).reset_index(
        drop=True
    )
    opt = opt.sort_values(["_ord", "final_score"], ascending=[True, False]).reset_index(
        drop=True
    )

    shared_keys = set(zip(cur["_mk"], cur["position"])) & set(
        zip(opt["_mk"], opt["position"])
    )

    rows: list[dict[str, Any]] = []
    used_cur: set[int] = set()
    used_opt: set[int] = set()
    pos_counters: dict[str, int] = {"GKP": 0, "DEF": 0, "MID": 0, "FWD": 0}

    def _forge_meta(surname: str, pos: str) -> tuple[str, int]:
        return forge_lookup.get((sanitize_name(surname), pos), ("", 0))

    # 1. Core locks first
    for o_idx, o_row in opt.iterrows():
        key = (str(o_row["_mk"]), str(o_row["position"]))
        if key not in shared_keys:
            continue
        c_matches = cur[
            (cur["_mk"] == o_row["_mk"])
            & (cur["position"] == o_row["position"])
            & (~cur.index.isin(used_cur))
        ]
        if c_matches.empty:
            continue
        c_idx = int(c_matches.index[0])
        c_row = cur.loc[c_idx]
        pos = str(o_row["position"])
        pos_counters[pos] += 1
        slot = pos if pos == "GKP" else f"{pos}{pos_counters[pos]}"
        used_cur.add(c_idx)
        used_opt.add(int(o_idx))
        f_cls, f_rob = _forge_meta(str(o_row["surname"]), pos)
        rows.append(
            {
                "gw": gw,
                "gw_label": f"GW{gw}",
                "slot": slot,
                "pos_order": POS_ORDER.get(pos, 9),
                "position": pos,
                "is_lock": True,
                "status_label": "CORE LOCK",
                "cur_surname": str(c_row["surname"]),
                "cur_team_tla": str(c_row["team_tla"]),
                "cur_price": round(float(c_row["cp"]), 1),
                "cur_score": round(float(c_row["final_score"]), 4),
                "opt_surname": str(o_row["surname"]),
                "opt_team_tla": str(o_row["team_tla"]),
                "opt_price": round(float(o_row["price"]), 1),
                "opt_score": round(float(o_row["final_score"]), 4),
                "score_delta": 0.0,
                "cost_delta": round(float(o_row["price"]) - float(c_row["cp"]), 1),
                "forge_classification": f_cls,
                "forge_robustness_pct": f_rob,
            }
        )

    # 2. Same-position upgrades
    for pos in ("GKP", "DEF", "MID", "FWD"):
        rem_c = cur[(cur["position"] == pos) & (~cur.index.isin(used_cur))]
        rem_o = opt[(opt["position"] == pos) & (~opt.index.isin(used_opt))]
        for (c_idx, c_row), (o_idx, o_row) in zip(rem_c.iterrows(), rem_o.iterrows()):
            pos_counters[pos] += 1
            slot = pos if pos == "GKP" else f"{pos}{pos_counters[pos]}"
            used_cur.add(int(c_idx))
            used_opt.add(int(o_idx))
            d_score = float(o_row["final_score"]) - float(c_row["final_score"])
            d_cost = float(o_row["price"]) - float(c_row["cp"])
            f_cls, f_rob = _forge_meta(str(o_row["surname"]), pos)
            rows.append(
                {
                    "gw": gw,
                    "gw_label": f"GW{gw}",
                    "slot": slot,
                    "pos_order": POS_ORDER.get(pos, 9),
                    "position": pos,
                    "is_lock": False,
                    "status_label": "UPGRADE" if d_score > 0.5 else "PARITY",
                    "cur_surname": str(c_row["surname"]),
                    "cur_team_tla": str(c_row["team_tla"]),
                    "cur_price": round(float(c_row["cp"]), 1),
                    "cur_score": round(float(c_row["final_score"]), 4),
                    "opt_surname": str(o_row["surname"]),
                    "opt_team_tla": str(o_row["team_tla"]),
                    "opt_price": round(float(o_row["price"]), 1),
                    "opt_score": round(float(o_row["final_score"]), 4),
                    "score_delta": round(d_score, 4),
                    "cost_delta": round(d_cost, 1),
                    "forge_classification": f_cls,
                    "forge_robustness_pct": f_rob,
                }
            )

    # 3. Cross-position formation flex swaps
    rem_c_flex = cur[~cur.index.isin(used_cur)]
    rem_o_flex = opt[~opt.index.isin(used_opt)]
    for flex_i, ((_, c_row), (_, o_row)) in enumerate(
        zip(rem_c_flex.iterrows(), rem_o_flex.iterrows()), start=1
    ):
        d_score = float(o_row["final_score"]) - float(c_row["final_score"])
        d_cost = float(o_row["price"]) - float(c_row["cp"])
        f_cls, f_rob = _forge_meta(str(o_row["surname"]), str(o_row["position"]))
        rows.append(
            {
                "gw": gw,
                "gw_label": f"GW{gw}",
                "slot": f"FLX{flex_i}",
                "pos_order": 4,
                "position": f"{c_row['position']}→{o_row['position']}",
                "is_lock": False,
                "status_label": "FLEX SWAP",
                "cur_surname": f"{c_row['surname']} ({c_row['position']})",
                "cur_team_tla": str(c_row["team_tla"]),
                "cur_price": round(float(c_row["cp"]), 1),
                "cur_score": round(float(c_row["final_score"]), 4),
                "opt_surname": f"{o_row['surname']} ({o_row['position']})",
                "opt_team_tla": str(o_row["team_tla"]),
                "opt_price": round(float(o_row["price"]), 1),
                "opt_score": round(float(o_row["final_score"]), 4),
                "score_delta": round(d_score, 4),
                "cost_delta": round(d_cost, 1),
                "forge_classification": f_cls,
                "forge_robustness_pct": f_rob,
            }
        )

    rows.sort(
        key=lambda r: (
            int(r["pos_order"]),
            0 if r["is_lock"] else 1,
            -float(r["opt_score"]),
        )
    )
    for slot_ord, rec in enumerate(rows, start=1):
        rec["slot_order"] = slot_ord
    return rows


def _build_fixture_rows(
    gw: int,
    fixtures_df: pd.DataFrame,
    fixture_weights: list[float],
    pro_att: set[str],
    pro_def: set[str],
    cur_att: set[str],
    cur_def: set[str],
    fdr_ranking_mode: str = DEFAULT_FDR_RANKING_MODE,
    fdr_rank_center: float = DEFAULT_FDR_RANK_CENTER,
    fdr_rank_scale: float = DEFAULT_FDR_RANK_SCALE,
) -> tuple[
    list[dict[str, Any]],
    dict[str, tuple[float, float]],
    dict[str, tuple[float, float]],
]:
    """Builds normalized fixture rows & returns raw + ranked flat 5-GW FDR maps."""
    f_df = fixtures_df.copy()
    f_df["gw_num"] = f_df["Gameweek"].astype(str).str.extract(r"(\d+)")[0].astype(int)
    f_df = f_df.sort_values(["Team", "gw_num"]).reset_index(drop=True)

    # Normalize forward weights for upcoming window
    horizon = len(fixture_weights)
    w_arr = np.array(fixture_weights, dtype=float)
    w_sum = float(w_arr.sum()) if float(w_arr.sum()) > 0 else 1.0
    w_norm = w_arr / w_sum

    # Build active-horizon frame across all teams and apply canonical FDR ranking
    up_all = f_df[f_df["gw_num"] >= gw].copy()
    if up_all.empty:
        up_all = f_df.copy()
    up_all = up_all.sort_values(["Team", "gw_num"]).copy()
    if horizon > 0:
        up_all = up_all[up_all.groupby("Team").cumcount() < horizon].copy()
    up_all["GW_Num"] = up_all["gw_num"]
    ranked_up = apply_fixture_fdr_ranking(
        up_all,
        mode=fdr_ranking_mode,
        center=fdr_rank_center,
        scale=fdr_rank_scale,
    )
    ranked_lookup: dict[tuple[str, int], tuple[float, float]] = {
        (str(r["Team"]).strip(), int(r["gw_num"])): (
            float(r["FDR_A"]),
            float(r["FDR_D"]),
        )
        for _, r in ranked_up.iterrows()
    }
    ranked_by_team: dict[str, pd.DataFrame] = {
        str(tla).strip(): grp.sort_values("gw_num").reset_index(drop=True)
        for tla, grp in ranked_up.groupby("Team")
    }

    flat_raw_map: dict[str, tuple[float, float]] = {}
    flat_ranked_map: dict[str, tuple[float, float]] = {}
    records: list[dict[str, Any]] = []

    for team_tla, grp in f_df.groupby("Team"):
        tla = str(team_tla).strip()
        grp_sorted = grp.sort_values("gw_num").reset_index(drop=True)
        upcoming = grp_sorted[grp_sorted["gw_num"] >= gw].reset_index(drop=True)
        if upcoming.empty:
            upcoming = grp_sorted.copy()

        # Weighted forward averages (exact grand_synthesis convention)
        up_slice = upcoming.iloc[:horizon]
        w_slice = fixture_weights[: len(up_slice)]
        w_fdr_a = float(np.average(up_slice["FDR_A"].astype(float), weights=w_slice))
        w_fdr_d = float(np.average(up_slice["FDR_D"].astype(float), weights=w_slice))
        flat_fdr_a = float(up_slice["FDR_A"].astype(float).mean())
        flat_fdr_d = float(up_slice["FDR_D"].astype(float).mean())
        flat_raw_map[tla] = (flat_fdr_a, flat_fdr_d)

        rk_grp = ranked_by_team.get(tla)
        if rk_grp is not None and not rk_grp.empty:
            rk_w = fixture_weights[: len(rk_grp)]
            w_rk_a = float(np.average(rk_grp["FDR_A"].astype(float), weights=rk_w))
            w_rk_d = float(np.average(rk_grp["FDR_D"].astype(float), weights=rk_w))
            flat_rk_a = float(rk_grp["FDR_A"].astype(float).mean())
            flat_rk_d = float(rk_grp["FDR_D"].astype(float).mean())
        else:
            w_rk_a, w_rk_d = w_fdr_a, w_fdr_d
            flat_rk_a, flat_rk_d = flat_fdr_a, flat_fdr_d
        flat_ranked_map[tla] = (flat_rk_a, flat_rk_d)

        up_index_by_gw = {
            int(r["gw_num"]): i for i, (_, r) in enumerate(up_slice.iterrows())
        }

        for _, row in grp_sorted.iterrows():
            f_gw_num = int(row["gw_num"])
            slot = up_index_by_gw.get(f_gw_num)
            is_upcoming = slot is not None
            h_slot = (slot + 1) if slot is not None else 0
            h_weight = float(w_norm[slot]) if slot is not None else 0.0
            opp = str(row["Opponent"]).strip()
            loc = str(row["Location"]).strip()
            raw_a = float(row["FDR_A"])
            raw_d = float(row["FDR_D"])
            rk_a, rk_d = ranked_lookup.get((tla, f_gw_num), (raw_a, raw_d))
            records.append(
                {
                    "gw": gw,
                    "gw_label": f"GW{gw}",
                    "team_tla": tla,
                    "fixture_gw": str(row["Gameweek"]).strip(),
                    "fixture_gw_num": f_gw_num,
                    "is_upcoming": is_upcoming,
                    "horizon_slot": h_slot,
                    "horizon_weight_pct": round(h_weight * 100.0, 1),
                    "opponent": opp,
                    "location": loc,
                    "matchup_label": f"{opp} ({loc})",
                    "fdr": float(row["FDR"]),
                    "fdr_a": raw_a,
                    "fdr_d": raw_d,
                    "ranked_fdr_a": round(rk_a, 1),
                    "ranked_fdr_d": round(rk_d, 1),
                    "weighted_fdr_a": round(w_fdr_a, 1),
                    "weighted_fdr_d": round(w_fdr_d, 1),
                    "weighted_ranked_fdr_a": round(w_rk_a, 1),
                    "weighted_ranked_fdr_d": round(w_rk_d, 1),
                    "flat_fdr_a": round(flat_fdr_a, 1),
                    "flat_fdr_d": round(flat_fdr_d, 1),
                    "flat_ranked_fdr_a": round(flat_rk_a, 1),
                    "flat_ranked_fdr_d": round(flat_rk_d, 1),
                    "in_prophecy_att": tla in pro_att,
                    "in_prophecy_def": tla in pro_def,
                    "in_current_att": tla in cur_att,
                    "in_current_def": tla in cur_def,
                }
            )
    return records, flat_raw_map, flat_ranked_map


def _compute_retrospective_tables(
    gw_snapshots: dict[int, pd.DataFrame],
    prophecy_xis: dict[int, pd.DataFrame],
    current_xis: dict[int, pd.DataFrame],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Computes clean 1-GW walk-forward realized points & rank correlations."""
    gws = sorted(gw_snapshots.keys())
    summary_rows: list[dict[str, Any]] = []
    player_rows: list[dict[str, Any]] = []

    cum_pro = 0.0
    cum_cur = 0.0

    for gw_from, gw_to in zip(gws, gws[1:]):
        if gw_to != gw_from + 1:
            continue

        df_from = gw_snapshots[gw_from]
        df_to = gw_snapshots[gw_to]

        # Skip transitions lacking Raw_TP (e.g. GW1-GW3 Bayesian annualized snapshots)
        if not bool((df_from["has_raw_tp"]).any()) or not bool(
            (df_to["has_raw_tp"]).any()
        ):
            continue

        pts_from: dict[tuple[str, str], float] = {
            (str(r["surname"]).strip(), str(r["team"]).strip()): float(r["raw_tp"])
            for _, r in df_from.iterrows()
        }
        pts_to: dict[tuple[str, str], float] = {
            (str(r["surname"]).strip(), str(r["team"]).strip()): float(r["raw_tp"])
            for _, r in df_to.iterrows()
        }

        common_keys = set(pts_from.keys()) & set(pts_to.keys())
        if not common_keys:
            continue

        deltas = {k: pts_to[k] - pts_from[k] for k in common_keys}
        max_abs_delta = max((abs(v) for v in deltas.values()), default=0.0)
        # Skip duplicate identical snapshots (e.g. gw9 -> gw10 0.0 delta across pool)
        if max_abs_delta < 1e-6:
            continue

        def _score_xi(xi_df: pd.DataFrame | None) -> tuple[float, str, float, float]:
            if xi_df is None or xi_df.empty:
                return 0.0, "", 0.0, 0.0
            xi_pts = 0.0
            for _, r in xi_df.iterrows():
                k = (str(r["surname"]).strip(), str(r["team"]).strip())
                xi_pts += deltas.get(k, 0.0)
            cap_row = xi_df.sort_values("final_score", ascending=False).iloc[0]
            cap_name = str(cap_row["surname"]).strip()
            cap_key = (cap_name, str(cap_row["team"]).strip())
            cap_pts = deltas.get(cap_key, 0.0)
            return (
                round(xi_pts, 1),
                cap_name,
                round(cap_pts, 1),
                round(xi_pts + cap_pts, 1),
            )

        pro_xi_pts, pro_cap, pro_cap_pts, pro_tot = _score_xi(prophecy_xis.get(gw_from))
        cur_xi_pts, cur_cap, cur_cap_pts, cur_tot = _score_xi(current_xis.get(gw_from))
        alpha = round(pro_tot - cur_tot, 1)
        cum_pro = round(cum_pro + pro_tot, 1)
        cum_cur = round(cum_cur + cur_tot, 1)

        # Spearman rank correlation across active scorers present in both snapshots
        eval_rows: list[dict[str, Any]] = []
        pro_names = (
            set(prophecy_xis[gw_from]["surname"].astype(str))
            if gw_from in prophecy_xis and not prophecy_xis[gw_from].empty
            else set()
        )
        cur_names = (
            set(current_xis[gw_from]["surname"].astype(str))
            if gw_from in current_xis and not current_xis[gw_from].empty
            else set()
        )

        for _, r in df_from.iterrows():
            k = (str(r["surname"]).strip(), str(r["team"]).strip())
            if k not in deltas or float(r["tp"]) <= 0:
                continue
            actual = float(deltas[k])
            eval_rows.append(
                {
                    "gw_from": gw_from,
                    "gw_to": gw_to,
                    "transition_label": f"GW{gw_from} → GW{gw_to}",
                    "surname": str(r["surname"]),
                    "team_tla": str(r["team_tla"]),
                    "position": str(r["position"]),
                    "price": round(float(r["price"]), 1),
                    "final_score": round(float(r["final_score"]), 3),
                    "adjusted_form": round(float(r["adjusted_form"]), 2),
                    "effective_fdr_5gw": round(float(r["effective_fdr_5gw"]), 1),
                    "actual_next_gw_pts": round(actual, 1),
                    "in_prophecy_xi": str(r["surname"]) in pro_names,
                    "in_current_xi": str(r["surname"]) in cur_names,
                    "is_prophecy_captain": str(r["surname"]) == pro_cap,
                }
            )

        eval_df = pd.DataFrame(eval_rows)
        spearman_final = 0.0
        spearman_form = 0.0
        if len(eval_df) >= 10:
            actual_rank = eval_df["actual_next_gw_pts"].rank(method="average")
            c1 = eval_df["final_score"].rank(method="average").corr(actual_rank)
            c2 = eval_df["adjusted_form"].rank(method="average").corr(actual_rank)
            spearman_final = round(float(c1), 4) if pd.notna(c1) else 0.0
            spearman_form = round(float(c2), 4) if pd.notna(c2) else 0.0

        summary_rows.append(
            {
                "gw_from": gw_from,
                "gw_to": gw_to,
                "transition_label": f"GW{gw_from} → GW{gw_to}",
                "model_era": str(df_from["model_era"].iloc[0]),
                "prophecy_xi_actual_pts": pro_xi_pts,
                "prophecy_captain": pro_cap,
                "prophecy_captain_pts": pro_cap_pts,
                "prophecy_total_with_cap": pro_tot,
                "current_xi_actual_pts": cur_xi_pts,
                "current_captain": cur_cap,
                "current_captain_pts": cur_cap_pts,
                "current_total_with_cap": cur_tot,
                "alpha_pts": alpha,
                "cum_prophecy_pts": cum_pro,
                "cum_current_pts": cum_cur,
                "cum_alpha_pts": round(cum_pro - cum_cur, 1),
                "spearman_final_score": spearman_final,
                "spearman_adjusted_form": spearman_form,
                "players_evaluated": len(eval_df),
            }
        )
        player_rows.extend(eval_rows)

    return summary_rows, player_rows


def export_dashboard_data(
    repo_root: str | Path = ".",
    output_dir: str | Path | None = None,
) -> DashboardExportResult:
    """Exports all normalized analytics tables for the Evidence + DuckDB dashboard.

    Args:
        repo_root: Project root containing ``config.yaml`` and ``gw*`` vaults.
        output_dir: Target directory for normalized CSV sources
            (defaults to ``<repo_root>/dashboard/sources/fpl``).

    Returns:
        DashboardExportResult summarizing exported gameweeks and table row counts.
    """
    root = Path(repo_root).resolve()
    out_dir = (
        Path(output_dir).resolve()
        if output_dir is not None
        else root / "dashboard" / "sources" / "fpl"
    )
    out_dir.mkdir(parents=True, exist_ok=True)

    cfg = _load_master_config(root)
    solver_cfg = cfg.get("pyomo_solver", {}) if isinstance(cfg, dict) else {}
    temporal_cfg = cfg.get("temporal_discounting", {}) if isinstance(cfg, dict) else {}

    fdr_parity = _get_float(solver_cfg, "fdr_parity", 1190.0)
    fdr_def_exp = _get_float(solver_cfg, "fdr_def_exponent", 1.90)
    fdr_att_exp = _get_float(solver_cfg, "fdr_att_exponent", 1.10)
    form_weight = _get_float(solver_cfg, "form_factor_weight", 0.95)
    form_transform = str(solver_cfg.get("form_transform", "signed_log1p")).lower()
    form_saturation_scale = max(
        _get_float(solver_cfg, "form_saturation_scale", 6.0), 1e-6
    )
    spp_scale = _get_float(solver_cfg, "spp_scale", 0.75)
    spp_cap = _get_float(solver_cfg, "spp_cap", 5.5)
    pp_normalization = str(solver_cfg.get("pp_normalization", "deann_div_gw")).lower()
    form_model = str(solver_cfg.get("form_model", "retrospective")).lower()
    red_zone_threshold = _get_float(solver_cfg, "red_zone_threshold", 1250.0)
    red_zone_limit = _get_int(solver_cfg, "red_zone_limit", 2)
    raw_weights = temporal_cfg.get("fixture_weights", [1.0, 0.35, 0.15, 0.05, 0.02])
    fixture_weights = (
        [float(w) for w in raw_weights]
        if isinstance(raw_weights, list) and len(raw_weights) > 0
        else [1.0, 0.35, 0.15, 0.05, 0.02]
    )
    fdr_ranking_mode, fdr_rank_center, fdr_rank_scale = extract_fdr_ranking_params(
        temporal_cfg
    )

    gw_dirs = discover_gw_dirs(root)
    if not gw_dirs:
        raise FileNotFoundError(f"No finalized gw* vaults found under {root}")

    latest_gw = gw_dirs[-1][0]

    all_players: list[pd.DataFrame] = []
    all_xi_matchups: list[dict[str, Any]] = []
    all_gw_summaries: list[dict[str, Any]] = []
    all_squad_audits: list[dict[str, Any]] = []
    all_fixtures: list[dict[str, Any]] = []
    all_forge: list[dict[str, Any]] = []
    all_form_frauds: list[dict[str, Any]] = []

    gw_snapshots: dict[int, pd.DataFrame] = {}
    prophecy_xis: dict[int, pd.DataFrame] = {}
    current_xis: dict[int, pd.DataFrame] = {}

    orig_cwd = Path.cwd()
    try:
        os.chdir(root)
        for gw, gw_dir in gw_dirs:
            raw_df = pd.read_csv(gw_dir / "fpl_master_database_FINAL_v5.csv")
            fixtures_path = gw_dir / "fixtures.csv"
            fixtures_df = (
                pd.read_csv(fixtures_path) if fixtures_path.exists() else pd.DataFrame()
            )
            squad_path = gw_dir / "squad.csv"
            squad_df = (
                pd.read_csv(squad_path) if squad_path.exists() else pd.DataFrame()
            )

            # Normalize player base columns defensively across GW1..GW14 schemas
            p = pd.DataFrame(index=raw_df.index)
            p["gw"] = gw
            p["gw_label"] = f"GW{gw}"
            p["surname"] = _safe_str(raw_df, "Surname")
            p["team"] = _safe_str(raw_df, "Team")
            p["team_tla"] = (
                _safe_str(raw_df, "Team_TLA")
                .replace("", np.nan)
                .fillna(p["team"].map(TEAM_NAME_TO_TLA))
                .fillna(p["team"].str[:3].str.upper())
            )
            p["position"] = _safe_str(raw_df, "Position")
            p["pos_order"] = p["position"].map(POS_ORDER).fillna(9).astype(int)
            p["price"] = _safe_numeric(raw_df, "Price").round(1)
            p["tp"] = _safe_numeric(raw_df, "TP")
            has_raw_tp = "Raw_TP" in raw_df.columns
            p["has_raw_tp"] = has_raw_tp
            p["raw_tp"] = _safe_numeric(raw_df, "Raw_TP") if has_raw_tp else p["tp"]
            p["ppm"] = _safe_numeric(raw_df, "PPM").round(2)
            p["status"] = _safe_str(raw_df, "Status", "OK")
            p["form_status"] = _safe_str(
                raw_df,
                "Form_Status",
                "OK" if "Adjusted_Form" in raw_df.columns else "N/A",
            )
            p["raw_form"] = _safe_numeric(raw_df, "Raw_Form").round(2)
            p["adjusted_form"] = _safe_numeric(raw_df, "Adjusted_Form").round(2)
            p["form_factor"] = _safe_numeric(raw_df, "Form_Factor").round(2)
            p["form_efficiency"] = _safe_numeric(raw_df, "Form_Efficiency").round(2)
            p["form_fraud_delta"] = (p["adjusted_form"] - p["raw_form"]).round(2)
            p["captaincy_coef"] = _safe_numeric(raw_df, "Captaincy_Coef", 1.0).round(2)
            p["pp"] = _safe_numeric(raw_df, "PP").round(2)
            p["spp"] = _safe_numeric(raw_df, "SPP").round(2)
            p["fdr_a_5gw"] = _safe_numeric(
                raw_df, "FDR_A_Horizon_5GW", fdr_parity
            ).round(1)
            p["fdr_d_5gw"] = _safe_numeric(
                raw_df, "FDR_D_Horizon_5GW", fdr_parity
            ).round(1)
            raw_eff_fdr = _safe_numeric(raw_df, "Effective_FDR_Horizon_5GW", fdr_parity)
            has_ranked_fdr = "Raw_Effective_FDR_Horizon_5GW" in raw_df.columns
            p["effective_fdr_5gw"] = raw_eff_fdr.round(2)
            p["raw_effective_fdr_5gw"] = (
                _safe_numeric(
                    raw_df, "Raw_Effective_FDR_Horizon_5GW", fdr_parity
                ).round(2)
                if has_ranked_fdr
                else raw_eff_fdr.round(2)
            )
            p["projected_score"] = _safe_numeric(raw_df, "Projected_Score").round(2)
            p["final_score"] = _safe_numeric(raw_df, "Final_Score").round(4)

            # Determine model era:
            # - trinity_v3_rate: Option A per-GW normalized (Current_GW present & max_score > 5)
            # - trinity_v3: cumulative-season V3 (GW8..GW14)
            # - legacy_v2: early divisor-based V2 (GW1..GW7)
            max_score = float(p["final_score"].max()) if not p.empty else 0.0
            if max_score > 5.0 and "Current_GW" in raw_df.columns:
                model_era = "trinity_v3_rate"
            elif max_score > 5.0:
                model_era = "trinity_v3"
            else:
                model_era = "legacy_v2"
            p["model_era"] = model_era

            # Exact Chimera V3 Sovereign Trinity component breakdown (unrounded FDR)
            fdr_input = pd.DataFrame(
                {
                    "Effective_FDR_Horizon_5GW": raw_eff_fdr,
                    "Position": p["position"],
                }
            )
            fdr_mult = compute_positional_fdr_multiplier(
                fdr_input,
                parity=fdr_parity,
                def_exponent=fdr_def_exp,
                att_exponent=fdr_att_exp,
            )
            form_metric = (
                p["adjusted_form"]
                if (form_model == "retrospective" and "Adjusted_Form" in raw_df.columns)
                else p["form_factor"]
            )

            if pp_normalization == "deann_div_gw" and model_era == "trinity_v3_rate":
                pp_div = 38.0 if gw < 6 else float(max(1, gw))
                eff_spp_scale = spp_scale
                eff_form_weight = form_weight
                eff_form_transform = form_transform
                eff_spp_cap: float | None = spp_cap
            elif model_era == "trinity_v3":
                pp_div = 1.0
                eff_spp_scale = 1.0
                eff_form_weight = 0.80
                eff_form_transform = "linear"
                eff_spp_cap = None
            else:
                pp_div = 1.0
                eff_spp_scale = 1.0
                eff_form_weight = form_weight
                eff_form_transform = "linear"
                eff_spp_cap = None

            pp_eff = p["pp"] / pp_div
            pp_fdr_pts = pp_eff * fdr_mult

            if eff_form_transform == "signed_log1p":
                form_eff = np.sign(form_metric) * np.log1p(
                    np.abs(form_metric) / form_saturation_scale
                )
            else:
                form_eff = form_metric
            spp_eff = (
                p["spp"].clip(lower=0.0, upper=eff_spp_cap)
                if eff_spp_cap is not None
                else p["spp"]
            )
            spp_pts = spp_eff * eff_spp_scale * (fdr_mult**0.5)
            form_pts = form_eff * eff_form_weight
            v3_total = pp_fdr_pts + spp_pts + form_pts

            # Preserve exact historical decomposition for pre-saturation rate vaults (e.g. GW15/GW16)
            if (
                model_era == "trinity_v3_rate"
                and not p.empty
                and float((v3_total - p["final_score"]).abs().max()) > 0.25
            ):
                lin_spp_pts = p["spp"] * 0.20 * (fdr_mult**0.5)
                lin_form_pts = form_metric * 0.08
                lin_total = pp_fdr_pts + lin_spp_pts + lin_form_pts
                if float((lin_total - p["final_score"]).abs().max()) < float(
                    (v3_total - p["final_score"]).abs().max()
                ):
                    eff_spp_scale = 0.20
                    eff_spp_cap = None
                    spp_eff = p["spp"]
                    spp_pts = lin_spp_pts
                    form_pts = lin_form_pts
                    v3_total = lin_total

            # Fixture-neutral score (ratio = 1.0 => mult = parity/1000) for regime shift
            neutral_mult = fdr_parity / 1000.0
            neutral_score = (
                (pp_eff * neutral_mult)
                + (spp_eff * eff_spp_scale * (neutral_mult**0.5))
                + form_pts
            )

            p["fdr_multiplier"] = fdr_mult.round(4)
            p["base_tp_pts"] = (p["tp"] / pp_div).round(2)
            p["captaincy_pts"] = ((p["pp"] - p["tp"]) / pp_div).round(2)
            p["fdr_swing_pts"] = (pp_fdr_pts - pp_eff).round(2)
            p["pp_fdr_pts"] = pp_fdr_pts.round(2)
            p["spp_pts"] = spp_pts.round(2)
            p["form_pts"] = form_pts.round(2)
            p["v3_reconstructed_score"] = v3_total.round(4)
            p["neutral_fdr_score"] = neutral_score.round(4)
            p["score_per_million"] = np.where(
                p["price"] > 0, (p["final_score"] / p["price"]).round(2), 0.0
            )
            p["in_red_zone"] = p["effective_fdr_5gw"] > red_zone_threshold

            # Parse prophecy and current squad
            proph = parse_prophecy_markdown(gw_dir / "squad_prophecy.md", p)
            opt_xi = proph["xi"] if proph else pd.DataFrame()
            opt_bench = proph["bench"] if proph else pd.DataFrame()

            cur_xi, cur_bench, cur_form, cur_full = resolve_current_squad_best_xi(
                squad_df, p
            )

            pro_xi_keys = (
                {
                    (sanitize_name(str(r["surname"])), str(r["position"]))
                    for _, r in opt_xi.iterrows()
                }
                if not opt_xi.empty
                else set()
            )
            pro_bench_keys = (
                {
                    (sanitize_name(str(r["surname"])), str(r["position"]))
                    for _, r in opt_bench.iterrows()
                }
                if not opt_bench.empty
                else set()
            )
            cur_sq_keys = (
                {
                    (sanitize_name(str(r["surname"])), str(r["position"]))
                    for _, r in cur_full.iterrows()
                }
                if not cur_full.empty
                else set()
            )
            cur_xi_keys = (
                {
                    (sanitize_name(str(r["surname"])), str(r["position"]))
                    for _, r in cur_xi.iterrows()
                }
                if not cur_xi.empty
                else set()
            )

            p_keys = list(
                zip(p["surname"].apply(sanitize_name), p["position"].astype(str))
            )
            p["in_prophecy_xi"] = [k in pro_xi_keys for k in p_keys]
            p["in_prophecy_bench"] = [k in pro_bench_keys for k in p_keys]
            p["in_current_squad"] = [k in cur_sq_keys for k in p_keys]
            p["in_current_xi"] = [k in cur_xi_keys for k in p_keys]

            roles: list[str] = []
            for in_pro, in_cur, in_pb in zip(
                p["in_prophecy_xi"], p["in_current_squad"], p["in_prophecy_bench"]
            ):
                if in_pro and in_cur:
                    roles.append("Core Lock")
                elif in_pro:
                    roles.append("Prophecy Upgrade")
                elif in_cur:
                    roles.append("Current Only")
                elif in_pb:
                    roles.append("Prophecy Bench")
                else:
                    roles.append("Pool")
            p["squad_role"] = roles

            # Fixtures & flat 5-GW FDR sensitivity comparison
            pro_att = (
                set(opt_xi[opt_xi["position"].isin(["MID", "FWD"])]["team_tla"])
                if not opt_xi.empty
                else set()
            )
            pro_def = (
                set(opt_xi[opt_xi["position"].isin(["GKP", "DEF"])]["team_tla"])
                if not opt_xi.empty
                else set()
            )
            cur_att = (
                set(
                    cur_full[
                        (cur_full["cp"] > 0)
                        & (cur_full["position"].isin(["MID", "FWD"]))
                    ]["team_tla"]
                )
                if not cur_full.empty
                else set()
            )
            cur_def = (
                set(
                    cur_full[
                        (cur_full["cp"] > 0)
                        & (cur_full["position"].isin(["GKP", "DEF"]))
                    ]["team_tla"]
                )
                if not cur_full.empty
                else set()
            )

            flat_raw_map: dict[str, tuple[float, float]] = {}
            flat_ranked_map: dict[str, tuple[float, float]] = {}
            if not fixtures_df.empty:
                fx_rows, flat_raw_map, flat_ranked_map = _build_fixture_rows(
                    gw,
                    fixtures_df,
                    fixture_weights,
                    pro_att,
                    pro_def,
                    cur_att,
                    cur_def,
                    fdr_ranking_mode=fdr_ranking_mode,
                    fdr_rank_center=fdr_rank_center,
                    fdr_rank_scale=fdr_rank_scale,
                )
                all_fixtures.extend(fx_rows)

            active_flat_map = flat_ranked_map if has_ranked_fdr else flat_raw_map
            flat_eff = [
                active_flat_map.get(str(tla), (float(ef), float(ef)))[
                    1 if pos in ("GKP", "DEF") else 0
                ]
                for tla, pos, ef in zip(
                    p["team_tla"], p["position"], p["effective_fdr_5gw"]
                )
            ]
            p["flat_5gw_fdr"] = np.round(flat_eff, 1)
            flat_mult = compute_positional_fdr_multiplier(
                pd.DataFrame(
                    {
                        "Effective_FDR_Horizon_5GW": p["flat_5gw_fdr"],
                        "Position": p["position"],
                    }
                ),
                parity=fdr_parity,
                def_exponent=fdr_def_exp,
                att_exponent=fdr_att_exp,
            )
            p["flat_horizon_score"] = (
                (p["pp"] * flat_mult) + (p["spp"] * (flat_mult**0.5)) + form_pts
            ).round(4)

            # Positional ranks across regimes
            p["pos_rank"] = (
                p.groupby("position")["final_score"]
                .rank(ascending=False, method="min")
                .astype(int)
            )
            p["flat_horizon_rank"] = (
                p.groupby("position")["flat_horizon_score"]
                .rank(ascending=False, method="min")
                .astype(int)
            )
            p["neutral_fdr_rank"] = (
                p.groupby("position")["neutral_fdr_score"]
                .rank(ascending=False, method="min")
                .astype(int)
            )
            p["fdr_rank_shift"] = p["neutral_fdr_rank"] - p["pos_rank"]

            # Exact Value Pareto Frontier per position
            p = compute_pareto_frontier(p)

            # Scenario Forge rows
            team_tla_lookup = dict(zip(p["team"], p["team_tla"]))
            forge_rows = parse_scenario_forge_markdown(
                gw_dir / "scenario_forge.md",
                gw=gw,
                team_tla_map=team_tla_lookup,
                owned_keys=cur_sq_keys,
                prophecy_xi_keys=pro_xi_keys,
            )
            all_forge.extend(forge_rows)

            forge_lookup: dict[tuple[str, str], tuple[str, int]] = {}
            for fr in forge_rows:
                fk = (sanitize_name(str(fr["surname"])), str(fr["position"]))
                forge_lookup[fk] = (
                    str(fr["classification"]),
                    int(fr["robustness_pct"]),
                )

            # XI Matchup pairing
            matchup_rows = pair_xi_slots(gw, cur_xi, opt_xi, forge_lookup)
            all_xi_matchups.extend(matchup_rows)

            # Squad Audit rows
            team_counts = (
                cur_full["team"].value_counts().to_dict() if not cur_full.empty else {}
            )
            for _, sr in cur_full.iterrows():
                mk = (str(sr["match_key"]), str(sr["position"]))
                status = str(sr["status"])
                cp = float(sr["cp"])
                fdr_v = float(sr["effective_fdr_5gw"])
                if status != "OK":
                    alert = status
                elif cp <= 0.0:
                    alert = "ZERO_PRICE"
                elif fdr_v > red_zone_threshold:
                    alert = "RED_ZONE"
                else:
                    alert = "OK"
                all_squad_audits.append(
                    {
                        "gw": gw,
                        "gw_label": f"GW{gw}",
                        "surname": str(sr["surname"]),
                        "team": str(sr["team"]),
                        "team_tla": str(sr["team_tla"]),
                        "position": str(sr["position"]),
                        "pos_order": POS_ORDER.get(str(sr["position"]), 9),
                        "is_starter": mk in cur_xi_keys,
                        "cp": round(cp, 1),
                        "sp": round(float(sr["sp"]), 1),
                        "pp_buy": round(float(sr["pp_buy"]), 1),
                        "status": status,
                        "alert_flag": alert,
                        "final_score": round(float(sr["final_score"]), 3),
                        "effective_fdr_5gw": round(fdr_v, 1),
                        "in_prophecy_xi": mk in pro_xi_keys,
                        "club_count": int(team_counts.get(str(sr["team"]), 1)),
                    }
                )

            # Form Frauds & Sleepers (RFC-011)
            active_form = p[p["tp"] > 0].copy()
            for _, fr_row in active_form.iterrows():
                raw_f = float(fr_row["raw_form"])
                adj_f = float(fr_row["adjusted_form"])
                delta_f = float(fr_row["form_fraud_delta"])
                ratio_f = round(adj_f / raw_f, 3) if raw_f > 0 else 0.0
                f_stat = str(fr_row["form_status"])
                if f_stat != "OK" or raw_f <= 0:
                    archetype = "Cold / N/A"
                elif ratio_f >= 1.22:
                    archetype = "Fixture-Hardened Sleeper"
                elif ratio_f <= 1.12:
                    archetype = "Stat-Padding Risk"
                else:
                    archetype = "Honest Form"
                all_form_frauds.append(
                    {
                        "gw": gw,
                        "gw_label": f"GW{gw}",
                        "surname": str(fr_row["surname"]),
                        "team": str(fr_row["team"]),
                        "team_tla": str(fr_row["team_tla"]),
                        "position": str(fr_row["position"]),
                        "price": round(float(fr_row["price"]), 1),
                        "raw_form": round(raw_f, 2),
                        "adjusted_form": round(adj_f, 2),
                        "form_efficiency": round(float(fr_row["form_efficiency"]), 2),
                        "form_fraud_delta": round(delta_f, 2),
                        "form_ratio": ratio_f,
                        "form_status": f_stat,
                        "form_archetype": archetype,
                        "final_score": round(float(fr_row["final_score"]), 3),
                        "in_prophecy_xi": bool(fr_row["in_prophecy_xi"]),
                        "in_current_squad": bool(fr_row["in_current_squad"]),
                    }
                )

            # Wildcard evaluator (RFC-004), scaled accurately for trinity_v3 vs legacy_v2
            wc_path_a = wc_path_b = wc_path_c = wc_adv = wc_thr = 0.0
            wc_trigger = False
            transfers_needed = 0
            cur_xi_score = (
                round(float(cur_xi["final_score"].sum()), 2)
                if not cur_xi.empty
                else 0.0
            )
            opt_xi_score = (
                round(float(opt_xi["final_score"].sum()), 2)
                if not opt_xi.empty
                else 0.0
            )
            if not squad_df.empty:
                try:
                    wc_res = calculate_squad_divergence(gw_dir.name)
                    transfers_needed = int(wc_res["transfers_needed"])
                    wc_thr = round(float(wc_res["threshold_pts"]), 1)
                    if model_era in ("trinity_v3", "trinity_v3_rate"):
                        # Convert V3 score into 5-GW expected FPL points
                        scale_5gw = (
                            5.0
                            if model_era == "trinity_v3_rate"
                            else 5.0 / max(float(gw), 1.0)
                        )
                        proj_cur_5gw = cur_xi_score * scale_5gw
                        proj_opt_5gw = opt_xi_score * scale_5gw
                        div_5gw = max(0.0, proj_opt_5gw - proj_cur_5gw)
                        hit_count = max(0, min(transfers_needed - 1, 4))
                        wc_path_a = round(proj_cur_5gw + min(div_5gw * 0.35, 12.0), 1)
                        wc_path_b = round(
                            (proj_cur_5gw + div_5gw * 0.75) - (hit_count * 4.0), 1
                        )
                        wc_path_c = round(proj_opt_5gw, 1)
                        wc_adv = round(wc_path_c - max(wc_path_a, wc_path_b), 1)
                        wc_trigger = wc_adv >= wc_thr
                    else:
                        wc_path_a = round(float(wc_res["path_a_pts"]), 1)
                        wc_path_b = round(float(wc_res["path_b_pts"]), 1)
                        wc_path_c = round(float(wc_res["path_c_pts"]), 1)
                        wc_adv = round(float(wc_res["wc_advantage"]), 1)
                        wc_trigger = bool(wc_res["should_trigger"])
                except Exception:
                    pass

            score_gain = round(opt_xi_score - cur_xi_score, 2)
            score_gain_pct = (
                round((score_gain / cur_xi_score) * 100.0, 2)
                if cur_xi_score > 0
                else 0.0
            )
            core_locks = sum(1 for r in matchup_rows if r["is_lock"])

            cur_xi_cost = (
                round(float(cur_xi["cp"].sum()), 1) if not cur_xi.empty else 0.0
            )
            opt_xi_cost = (
                round(float(opt_xi["price"].sum()), 1) if not opt_xi.empty else 0.0
            )
            tot_cost = round(float(proph["total_cost"]), 1) if proph else opt_xi_cost
            itb = round(float(proph["itb"]), 1) if proph else 0.0
            bench_cost = round(max(0.0, tot_cost - opt_xi_cost), 1)

            cap_name = ""
            vcap_name = ""
            rz_starters = 0
            if not opt_xi.empty:
                ranked_xi = opt_xi.sort_values("final_score", ascending=False)
                cap_name = str(ranked_xi.iloc[0]["surname"])
                if len(ranked_xi) >= 2:
                    vcap_name = str(ranked_xi.iloc[1]["surname"])
                rz_starters = int(
                    (opt_xi["effective_fdr_5gw"] > red_zone_threshold).sum()
                )

            bench_alerts_list = [
                f"{r['surname']} ({r['team_tla']}, {r['status']})"
                for _, r in cur_bench.iterrows()
                if float(r["cp"]) <= 0.0 or str(r["status"]) != "OK"
            ]
            club_cap_list = [
                f"{tm} ({cnt}/3)" for tm, cnt in sorted(team_counts.items()) if cnt >= 3
            ]

            all_gw_summaries.append(
                {
                    "gw": gw,
                    "gw_label": f"GW{gw}",
                    "is_latest": gw == latest_gw,
                    "model_era": model_era,
                    "active_pool_count": int((p["tp"] > 0).sum()),
                    "total_pool_count": int(len(p)),
                    "current_formation": cur_form,
                    "prophecy_formation": proph["formation"] if proph else "0–0–0",
                    "current_xi_score": cur_xi_score,
                    "prophecy_xi_score": opt_xi_score,
                    "score_gain": score_gain,
                    "score_gain_pct": score_gain_pct,
                    "core_locks_count": core_locks,
                    "transfers_needed": transfers_needed,
                    "current_xi_cost": cur_xi_cost,
                    "prophecy_xi_cost": opt_xi_cost,
                    "prophecy_squad_cost": tot_cost,
                    "prophecy_itb": itb,
                    "prophecy_bench_cost": bench_cost,
                    "captain": cap_name,
                    "vice_captain": vcap_name,
                    "red_zone_starters": rz_starters,
                    "wc_path_a": wc_path_a,
                    "wc_path_b": wc_path_b,
                    "wc_path_c": wc_path_c,
                    "wc_advantage": wc_adv,
                    "wc_threshold": wc_thr,
                    "wc_should_trigger": wc_trigger,
                    "bench_alerts": ", ".join(bench_alerts_list) or "None",
                    "club_cap_alerts": ", ".join(club_cap_list) or "None at 3/3 limit",
                    "has_scenario_forge": len(forge_rows) > 0,
                }
            )

            gw_snapshots[gw] = p
            prophecy_xis[gw] = opt_xi
            current_xis[gw] = cur_xi
            all_players.append(p)
    finally:
        os.chdir(orig_cwd)

    retro_summary, retro_players = _compute_retrospective_tables(
        gw_snapshots, prophecy_xis, current_xis
    )

    players_table = pd.concat(all_players, ignore_index=True).drop(
        columns=["has_raw_tp"]
    )

    config_meta_df = pd.DataFrame(
        [
            {
                "latest_gw": latest_gw,
                "latest_gw_label": f"GW{latest_gw}",
                "total_gws": len(gw_dirs),
                "fdr_parity": fdr_parity,
                "fdr_def_exponent": fdr_def_exp,
                "fdr_att_exponent": fdr_att_exp,
                "form_factor_weight": form_weight,
                "form_transform": form_transform,
                "form_saturation_scale": form_saturation_scale,
                "spp_scale": spp_scale,
                "spp_cap": spp_cap,
                "pp_normalization": pp_normalization,
                "form_model": form_model,
                "red_zone_threshold": red_zone_threshold,
                "red_zone_limit": red_zone_limit,
                "fixture_weights_str": ", ".join(f"{w:.2f}" for w in fixture_weights),
                "fdr_ranking_mode": fdr_ranking_mode,
                "fdr_rank_center": fdr_rank_center,
                "fdr_rank_scale": fdr_rank_scale,
            }
        ]
    )

    tables: dict[str, pd.DataFrame] = {
        "config_meta": config_meta_df,
        "players": players_table,
        "gw_summary": pd.DataFrame(all_gw_summaries).sort_values("gw", ascending=False),
        "xi_matchup": pd.DataFrame(all_xi_matchups),
        "squad_audit": pd.DataFrame(all_squad_audits),
        "fixtures": pd.DataFrame(all_fixtures),
        "scenario_forge": pd.DataFrame(all_forge),
        "form_frauds": pd.DataFrame(all_form_frauds),
        "retrospective": pd.DataFrame(retro_summary),
        "retrospective_players": pd.DataFrame(retro_players),
    }

    row_counts: dict[str, int] = {}
    for name, df in tables.items():
        csv_path = out_dir / f"{name}.csv"
        df.to_csv(csv_path, index=False)
        row_counts[name] = int(len(df))

    return DashboardExportResult(
        output_dir=out_dir,
        gameweeks=[gw for gw, _ in gw_dirs],
        latest_gw=latest_gw,
        row_counts=row_counts,
    )
