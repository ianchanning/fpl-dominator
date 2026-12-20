import os
import re
import sys
from statistics import NormalDist
from typing import Any, List, Mapping, Tuple, cast

import numpy as np
import pandas as pd
import yaml

VALID_FDR_RANKING_MODES = frozenset(
    {
        "raw",
        "gaussian_per_gw",
        "gaussian_window",
        "uniform_per_gw",
        "uniform_window",
    }
)
DEFAULT_FDR_RANKING_MODE = "gaussian_per_gw"
DEFAULT_FDR_RANK_CENTER = 1200.0
DEFAULT_FDR_RANK_SCALE = 90.0
_STD_NORMAL = NormalDist(0.0, 1.0)

TEAM_NAME_TO_TLA = {
    "Arsenal": "ARS",
    "Aston Villa": "AVL",
    "Bournemouth": "BOU",
    "Brentford": "BRE",
    "Brighton": "BHA",
    "Burnley": "BUR",
    "Chelsea": "CHE",
    "Coventry City": "COV",
    "Crystal Palace": "CRY",
    "Everton": "EVE",
    "Fulham": "FUL",
    "Hull City": "HUL",
    "Ipswich Town": "IPS",
    "Leeds": "LEE",
    "Liverpool": "LIV",
    "Man City": "MCI",
    "Man Utd": "MUN",
    "Newcastle": "NEW",
    "Nott'm Forest": "NFO",
    "Spurs": "TOT",
    "Sunderland": "SUN",
    "West Ham": "WHU",
    "Wolves": "WOL",
}


def compute_positional_fdr_multiplier(
    df: pd.DataFrame,
    parity: float = 1190.0,
    def_exponent: float = 1.90,
    att_exponent: float = 1.10,
) -> pd.Series:
    """Computes asymmetric positional FDR multiplier around parity.

    Canonical FDR uses higher = harder (~1050 easy, ~1201 neutral, ~1380 hard),
    so ``ratio = parity / fdr`` boosts easy fixtures (> 1.0) and penalizes tough
    fixtures (< 1.0). GKP/DEF receive a steeper exponent reflecting binary
    clean-sheet risk/reward, while MID/FWD receive a milder exponent reflecting
    goal/assist upside in tough fixtures.
    """
    if parity <= 0:
        raise ValueError(f"FDR parity must be positive, got {parity}")

    fdr = pd.to_numeric(df["Effective_FDR_Horizon_5GW"], errors="coerce").fillna(parity)
    ratio = (parity / fdr.clip(lower=100.0)).clip(lower=0.25, upper=2.0)
    exponents = np.where(
        df["Position"].isin(["GKP", "DEF"]), def_exponent, att_exponent
    )
    return (parity / 1000.0) * (ratio**exponents)


def compute_pp_divisor(
    df: pd.DataFrame,
    current_gw: int | None = None,
) -> float:
    """Returns the per-GW divisor for ``PP`` normalization (``deann_div_gw``).

    Resolves gameweek from explicit ``current_gw``, then ``Current_GW`` column,
    then defensive cold-start detection (``TP / Raw_TP`` ratio or positive ``PP``
    median > 95.0, avoiding late-season max-PP false positives).
    """
    gw_num: int | None = int(current_gw) if current_gw is not None else None
    if gw_num is None and "Current_GW" in df.columns:
        valid_gw = pd.to_numeric(df["Current_GW"], errors="coerce").dropna()
        if not valid_gw.empty:
            gw_num = int(valid_gw.iloc[0])
    if gw_num is not None:
        return 38.0 if gw_num < 6 else float(max(1, gw_num))

    # Fallback for legacy CSVs missing Current_GW
    if "TP" in df.columns and "Raw_TP" in df.columns:
        tp = pd.to_numeric(df["TP"], errors="coerce")
        raw_tp = pd.to_numeric(df["Raw_TP"], errors="coerce")
        valid_ratio = (tp / raw_tp.replace(0.0, np.nan)).dropna()
        if not valid_ratio.empty:
            return 38.0 if float(valid_ratio.median()) > 3.0 else 15.0

    pp_series = pd.to_numeric(df["PP"], errors="coerce").dropna()
    positive_pp = pp_series[pp_series > 0.0]
    if not positive_pp.empty and float(positive_pp.median()) > 95.0:
        return 38.0
    return 15.0


def extract_gw_number(gameweek_dir: str) -> int | None:
    """Extracts trailing gameweek number from a vault directory path (e.g. 'gw14' -> 14)."""
    dir_name = os.path.basename(os.path.normpath(gameweek_dir))
    match = re.search(r"(\d+)$", dir_name)
    return int(match.group(1)) if match else None


def _coerce_float(mapping: Mapping[str, Any], key: str, default: float) -> float:
    """Safely extracts a float parameter from a config mapping."""
    raw = mapping.get(key, default)
    if raw is None:
        return default
    try:
        return float(raw)
    except (TypeError, ValueError):
        return default


def extract_fdr_ranking_params(
    temporal_config: Mapping[str, Any] | None,
) -> Tuple[str, float, float]:
    """Extracts validated (mode, center, scale) FDR ranking settings from config."""
    cfg = temporal_config if isinstance(temporal_config, Mapping) else {}
    raw_mode = (
        str(cfg.get("fdr_ranking_mode", DEFAULT_FDR_RANKING_MODE)).strip().lower()
    )
    mode = raw_mode if raw_mode in VALID_FDR_RANKING_MODES else DEFAULT_FDR_RANKING_MODE
    center = _coerce_float(cfg, "fdr_rank_center", DEFAULT_FDR_RANK_CENTER)
    scale = _coerce_float(cfg, "fdr_rank_scale", DEFAULT_FDR_RANK_SCALE)
    if mode != "raw" and scale <= 0:
        scale = DEFAULT_FDR_RANK_SCALE
    return mode, center, scale


def load_fdr_ranking_config(
    config_path: str = "config.yaml",
) -> Tuple[str, float, float]:
    """Loads (fdr_ranking_mode, fdr_rank_center, fdr_rank_scale) from config.yaml."""
    if not os.path.exists(config_path):
        return (
            DEFAULT_FDR_RANKING_MODE,
            DEFAULT_FDR_RANK_CENTER,
            DEFAULT_FDR_RANK_SCALE,
        )
    try:
        with open(config_path, "r", encoding="utf-8") as f:
            loaded = yaml.safe_load(f)
        temporal_cfg = (
            loaded.get("temporal_discounting", {}) if isinstance(loaded, dict) else {}
        )
        return extract_fdr_ranking_params(temporal_cfg)
    except (OSError, yaml.YAMLError):
        return (
            DEFAULT_FDR_RANKING_MODE,
            DEFAULT_FDR_RANK_CENTER,
            DEFAULT_FDR_RANK_SCALE,
        )


def rank_fdr_series(
    series: pd.Series,
    shape: str,
    center: float = DEFAULT_FDR_RANK_CENTER,
    scale: float = DEFAULT_FDR_RANK_SCALE,
) -> pd.Series:
    """Maps raw FDR values onto a calibrated normal or uniform empirical rank scale.

    Preserves canonical higher = harder polarity using average mid-ranks so ties
    receive identical scores. Single-row or constant inputs return raw float
    values unchanged to avoid degenerate distortion.
    """
    values = pd.to_numeric(series, errors="coerce").astype(float)
    if shape == "raw":
        return values
    if scale <= 0:
        raise ValueError(f"FDR rank scale must be positive, got {scale}")

    valid_count = int(values.notna().sum())
    if valid_count <= 1 or int(values.nunique(dropna=True)) <= 1:
        return values

    ranks = values.rank(method="average")
    if shape == "gaussian":
        percentiles = ((ranks - 0.5) / float(valid_count)).clip(
            lower=1e-4, upper=1.0 - 1e-4
        )
        z_scores = percentiles.map(
            lambda p: _STD_NORMAL.inv_cdf(float(p)) if pd.notna(p) else np.nan
        )
        return center + (scale * z_scores)

    if shape == "uniform":
        unit_quantiles = (ranks - 1.0) / float(valid_count - 1)
        return center + ((2.0 * unit_quantiles - 1.0) * scale)

    raise ValueError(f"Unsupported FDR ranking shape: {shape!r}")


def apply_fixture_fdr_ranking(
    fixtures_df: pd.DataFrame,
    mode: str = DEFAULT_FDR_RANKING_MODE,
    center: float = DEFAULT_FDR_RANK_CENTER,
    scale: float = DEFAULT_FDR_RANK_SCALE,
    columns: Tuple[str, ...] = ("FDR_A", "FDR_D"),
) -> pd.DataFrame:
    """Applies empirical FDR rank normalization to fixture difficulty columns.

    Preserves unranked values in ``<col>_Raw`` columns while writing calibrated
    higher = harder values into ``<col>``.
    """
    normalized_mode = mode.strip().lower()
    if normalized_mode not in VALID_FDR_RANKING_MODES:
        raise ValueError(
            f"Unsupported fdr_ranking_mode: {mode!r}. "
            f"Expected one of {sorted(VALID_FDR_RANKING_MODES)}."
        )
    if normalized_mode != "raw" and scale <= 0:
        raise ValueError(f"FDR rank scale must be positive, got {scale}")

    ranked_df = fixtures_df.copy()
    for col in columns:
        if col in ranked_df.columns:
            raw_vals = pd.to_numeric(ranked_df[col], errors="coerce").astype(float)
            ranked_df[f"{col}_Raw"] = raw_vals
            ranked_df[col] = raw_vals

    if normalized_mode == "raw" or ranked_df.empty:
        return ranked_df

    shape, scope = normalized_mode.split("_", 1)
    if scope == "per_gw" and "GW_Num" not in ranked_df.columns:
        ranked_df["GW_Num"] = (
            ranked_df["Gameweek"].astype(str).str.extract(r"(\d+)")[0].astype(int)
        )

    for col in columns:
        raw_col = f"{col}_Raw"
        if raw_col not in ranked_df.columns:
            continue
        if scope == "per_gw":
            ranked_df[col] = ranked_df.groupby("GW_Num")[raw_col].transform(
                lambda s: rank_fdr_series(s, shape=shape, center=center, scale=scale)
            )
        else:
            ranked_df[col] = rank_fdr_series(
                ranked_df[raw_col], shape=shape, center=center, scale=scale
            )

    return ranked_df


def synthesize_omniscient_data(
    players_df: pd.DataFrame,
    fixtures_df: pd.DataFrame,
    fixture_weights: List[float],
    min_gw: int | None = None,
    fdr_ranking_mode: str = DEFAULT_FDR_RANKING_MODE,
    fdr_rank_center: float = DEFAULT_FDR_RANK_CENTER,
    fdr_rank_scale: float = DEFAULT_FDR_RANK_SCALE,
    pp_normalization: str = "raw",
) -> pd.DataFrame:
    """Merges prophetic player database with temporally weighted fixture FDR.

    Pure function operating entirely in memory.

    Args:
        players_df: Prophetic player DataFrame with 'Team', 'Position', 'PP', etc.
        fixtures_df: Fixture difficulty DataFrame with 'Team', 'Gameweek',
            'FDR_A', 'FDR_D'.
        fixture_weights: Array of temporal weights for discounting future fixtures.
        min_gw: Optional minimum GW number; drops stale prior-GW rows when present.
        fdr_ranking_mode: Empirical FDR rank normalization strategy applied before
            temporal weighting (default ``'gaussian_per_gw'``).
        fdr_rank_center: Neutral center of calibrated FDR scale (default ``1200.0``).
        fdr_rank_scale: Spread parameter — Gaussian std dev (default ``90.0``) or
            uniform half-width.

    Returns:
        Omniscient DataFrame containing Effective_FDR_Horizon_5GW,
        Raw_Effective_FDR_Horizon_5GW, and Projected_Score.

    Raises:
        ValueError: If unmapped team names or invalid ranking parameters are given.
    """
    p_df = players_df.copy()
    f_df = fixtures_df.copy()

    # 1. Prepare player team acronyms
    p_df["Team_TLA"] = p_df["Team"].replace(TEAM_NAME_TO_TLA)

    # Check for unmapped teams
    mask = p_df["Team_TLA"].isnull()
    if bool(mask.any()):
        unmapped_teams = list(set(p_df[mask]["Team"].tolist()))
        raise ValueError(
            f"Could not map the following team names to an acronym: {unmapped_teams}"
        )

    # 2. Sort fixtures chronologically, drop stale past GWs, and trim to active horizon
    f_df["GW_Num"] = f_df["Gameweek"].astype(str).str.extract(r"(\d+)")[0].astype(int)
    if min_gw is not None:
        upcoming = f_df[f_df["GW_Num"] >= min_gw]
        if not upcoming.empty:
            f_df = upcoming
    f_df = f_df.sort_values(by=["Team", "GW_Num"]).copy()

    horizon = len(fixture_weights)
    if horizon > 0:
        f_df = f_df[f_df.groupby("Team").cumcount() < horizon].copy()

    # Apply empirical FDR rank normalization over active horizon fixtures
    f_df = apply_fixture_fdr_ranking(
        f_df,
        mode=fdr_ranking_mode,
        center=fdr_rank_center,
        scale=fdr_rank_scale,
    )

    def weighted_fdr(series: pd.Series) -> float:
        s = series.iloc[:horizon]
        w = fixture_weights[: len(s)]
        return float(np.average(s, weights=w))

    fdr_horizon = (
        f_df.groupby("Team")
        .agg(
            FDR_A_Horizon_5GW=("FDR_A", weighted_fdr),
            FDR_D_Horizon_5GW=("FDR_D", weighted_fdr),
            Raw_FDR_A_Horizon_5GW=("FDR_A_Raw", weighted_fdr),
            Raw_FDR_D_Horizon_5GW=("FDR_D_Raw", weighted_fdr),
        )
        .reset_index()
    )
    fdr_horizon = fdr_horizon.rename(columns={"Team": "Team_TLA"})

    # 3. Merge prophetic and temporal realities
    omniscient_df = pd.merge(p_df, fdr_horizon, on="Team_TLA", how="left")
    if min_gw is not None:
        omniscient_df["Current_GW"] = int(min_gw)
    elif not f_df.empty and "GW_Num" in f_df.columns:
        omniscient_df["Current_GW"] = int(f_df["GW_Num"].min())

    # 4. Positional bifurcation (ranked effective + raw audit)
    is_defensive = omniscient_df["Position"].isin(["GKP", "DEF"])
    omniscient_df["Effective_FDR_Horizon_5GW"] = np.where(
        is_defensive,
        omniscient_df["FDR_D_Horizon_5GW"],
        omniscient_df["FDR_A_Horizon_5GW"],
    )
    omniscient_df["Raw_Effective_FDR_Horizon_5GW"] = np.where(
        is_defensive,
        omniscient_df["Raw_FDR_D_Horizon_5GW"],
        omniscient_df["Raw_FDR_A_Horizon_5GW"],
    )

    # 5. Forge Projected Score with asymmetric positional FDR elasticity
    fdr_multiplier = compute_positional_fdr_multiplier(omniscient_df)
    if pp_normalization.strip().lower() == "deann_div_gw":
        pp_divisor = compute_pp_divisor(omniscient_df, current_gw=min_gw)
        pp_for_proj = (
            pd.to_numeric(omniscient_df["PP"], errors="coerce").fillna(0.0) / pp_divisor
        )
    else:
        pp_for_proj = omniscient_df["PP"]
    omniscient_df["Projected_Score"] = (pp_for_proj * fdr_multiplier).round(2)

    return omniscient_df


def perform_grand_synthesis(
    gameweek_dir: str,
    fixture_weights: list[float] | None = None,
    fdr_ranking_mode: str | None = None,
    fdr_rank_center: float | None = None,
    fdr_rank_scale: float | None = None,
) -> bool:
    """Merges Prophetic and Temporal realities and persists the Omniscient DB.

    Maintains full backwards compatibility with commander and CLI gauntlet.
    """
    print("--- [3/4] GRAND SYNTHESIS PROTOCOL ONLINE ---")

    # --- Load Master Configuration ---
    temporal_config: Mapping[str, Any] = {}
    solver_config: Mapping[str, Any] = {}
    try:
        with open("config.yaml", "r", encoding="utf-8") as f:
            loaded_cfg = yaml.safe_load(f)
        if isinstance(loaded_cfg, dict):
            temporal_config = loaded_cfg.get("temporal_discounting", {}) or {}
            solver_config = loaded_cfg.get("pyomo_solver", {}) or {}
    except (FileNotFoundError, yaml.YAMLError) as e:
        if fixture_weights is None:
            print(
                f"!!! WARNING: Could not load or parse config.yaml: {e}. "
                f"Using default fallbacks (equal weights)."
            )

    if fixture_weights is not None:
        if len(fixture_weights) != 5:
            print(
                f"!!! WARNING: 'fixture_weights' should have 5 values. "
                f"Found {len(fixture_weights)}. Using equal weights."
            )
            weights = [1.0, 1.0, 1.0, 1.0, 1.0]
        else:
            weights = fixture_weights
        print(f"[+] Custom fixture weights provided: {weights}")
    else:
        raw_weights = temporal_config.get("fixture_weights", [1.0, 1.0, 1.0, 1.0, 1.0])
        weights = (
            list(raw_weights)
            if isinstance(raw_weights, list)
            else [1.0, 1.0, 1.0, 1.0, 1.0]
        )
        print("[+] Master configuration for Temporal Discounting loaded.")
        if len(weights) != 5:
            print(
                f"!!! WARNING: 'fixture_weights' in config should have 5 values. "
                f"Found {len(weights)}. Using equal weights."
            )
            weights = [1.0, 1.0, 1.0, 1.0, 1.0]

    cfg_mode, cfg_center, cfg_scale = extract_fdr_ranking_params(temporal_config)
    active_mode = fdr_ranking_mode if fdr_ranking_mode is not None else cfg_mode
    active_center = fdr_rank_center if fdr_rank_center is not None else cfg_center
    active_scale = fdr_rank_scale if fdr_rank_scale is not None else cfg_scale
    print(
        f"[+] FDR Ranking Protocol: mode='{active_mode}' "
        f"(center={active_center:.1f}, scale={active_scale:.1f})"
    )

    # --- File Paths ---
    prophetic_db_path = f"{gameweek_dir}/fpl_master_database_prophetic.csv"
    fixture_db_path = f"{gameweek_dir}/fixtures.csv"
    omniscient_db_path = f"{gameweek_dir}/fpl_master_database_OMNISCIENT.csv"

    # 1. Load Artifacts
    if not all(os.path.exists(p) for p in [prophetic_db_path, fixture_db_path]):
        print("!!! CRITICAL FAILURE: One or more source databases not found. Aborting.")
        return False

    players_df = pd.read_csv(prophetic_db_path)
    fixtures_df = pd.read_csv(fixture_db_path)
    print("[+] Both Prophetic and Fixture databases have been loaded.")

    active_pp_norm = str(solver_config.get("pp_normalization", "raw")).strip().lower()
    try:
        omniscient_df = synthesize_omniscient_data(
            players_df,
            fixtures_df,
            weights,
            min_gw=extract_gw_number(gameweek_dir),
            fdr_ranking_mode=active_mode,
            fdr_rank_center=active_center,
            fdr_rank_scale=active_scale,
            pp_normalization=active_pp_norm,
        )
    except ValueError as e:
        print(f"!!! CRITICAL FAILURE: {e}")
        return False

    print("[+] Prophetic and Temporal realities have been merged.")
    print("[+] 'Effective_FDR_Horizon_5GW' forged using positional bifurcation logic.")
    print("[+] Ultimate metric 'Projected_Score' has been forged using effective FDR.")

    # 2. Verification / Top prospects display
    print("\n--- TOP 15 PROSPECTS (BY PROJECTED SCORE OVER NEXT 5GW) ---")
    top_prospects = omniscient_df.sort_values(
        by="Projected_Score", ascending=False
    ).head(15)
    cols_to_show = [
        "Surname",
        "Team",
        "PP",
        "Effective_FDR_Horizon_5GW",
        "Projected_Score",
    ]
    subset_df = cast(pd.DataFrame, top_prospects[cols_to_show])
    print(subset_df.to_string(index=False))

    # 3. Save the Omniscient Database
    try:
        omniscient_df.to_csv(omniscient_db_path, index=False)
        print(
            f"\n--- SUCCESS: THE OMNISCIENT Database has been forged "
            f"at '{omniscient_db_path}' ---"
        )
        return True
    except Exception as e:
        print(
            f"!!! CRITICAL FAILURE: Could not save the omniscient database. Error: {e}"
        )
        return False


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(">>> ERROR: A gameweek directory must be provided.")
        print(">>> USAGE: python grand_synthesis.py gw4")
        sys.exit(1)

    gameweek_directory = sys.argv[1]
    perform_grand_synthesis(gameweek_directory)
