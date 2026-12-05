"""Dan Luu style unit and invariant tests for empirical FDR ranking.

Validates:
1. Independent mathematical oracle for Gaussian Probit & Uniform Quantile ranking.
2. Positional bias removal (FDR_A vs FDR_D both centered at 1200.0 per GW).
3. Per-GW column independence (far-horizon mutations cannot distort GW+1).
4. Active-horizon trimming guard (GW+6+ rows never pollute 5-GW ranking).
5. Defensive edge cases (single row, constant series, ties, invalid args, immutability).
6. End-to-end integration with synthesize_omniscient_data and Scenario Forge.
"""

from __future__ import annotations

import os
import tempfile
import unittest
from statistics import NormalDist

import numpy as np
import pandas as pd

from fpl_dominator.grand_synthesis import (
    apply_fixture_fdr_ranking,
    extract_fdr_ranking_params,
    rank_fdr_series,
    synthesize_omniscient_data,
)
from fpl_dominator.scenario_forge import create_scenario, run_scenario_matrix


def _independent_midrank_percentile(values: list[float], target: float) -> float:
    """Brute-force independent oracle for (less + 0.5 * equal) / n."""
    less = sum(1 for v in values if v < target)
    equal = sum(1 for v in values if v == target)
    return (less + 0.5 * equal) / len(values)


class TestFdrRanking(unittest.TestCase):
    def test_gaussian_probit_matches_independent_oracle_with_ties(self) -> None:
        raw = [1050.0, 1201.0, 1201.0, 1201.0, 1380.0]
        ranked = rank_fdr_series(
            pd.Series(raw), shape="gaussian", center=1200.0, scale=90.0
        )

        std_norm = NormalDist(0.0, 1.0)
        for idx, val in enumerate(raw):
            u = _independent_midrank_percentile(raw, val)
            expected = 1200.0 + 90.0 * std_norm.inv_cdf(u)
            self.assertAlmostEqual(float(ranked.iloc[idx]), expected, places=6)

        # Tied inputs receive identical center score (u = 0.5 => z = 0.0 => 1200.0)
        self.assertAlmostEqual(float(ranked.iloc[1]), 1200.0, places=6)
        self.assertAlmostEqual(float(ranked.iloc[2]), 1200.0, places=6)
        self.assertAlmostEqual(float(ranked.iloc[3]), 1200.0, places=6)

        # Strict higher = harder polarity and exact symmetry around 1200
        self.assertLess(float(ranked.iloc[0]), 1200.0)
        self.assertGreater(float(ranked.iloc[4]), 1200.0)
        self.assertAlmostEqual(float(ranked.mean()), 1200.0, places=6)

    def test_uniform_quantile_bounds_and_polarity(self) -> None:
        raw = [1020.0, 1150.0, 1201.0, 1280.0, 1390.0]
        ranked = rank_fdr_series(
            pd.Series(raw), shape="uniform", center=1200.0, scale=150.0
        )
        self.assertAlmostEqual(float(ranked.iloc[0]), 1050.0, places=6)
        self.assertAlmostEqual(float(ranked.iloc[2]), 1200.0, places=6)
        self.assertAlmostEqual(float(ranked.iloc[4]), 1350.0, places=6)
        self.assertTrue(ranked.is_monotonic_increasing)

    def test_per_gw_ranking_eliminates_positional_mean_bias(self) -> None:
        # Simulate severe FFS bias: FDR_A systematically 80 points lower than FDR_D
        teams = ["ARS", "BOU", "BRE", "CHE", "EVE", "LIV", "MCI", "NEW"]
        rows = []
        for idx, t in enumerate(teams):
            rows.append(
                {
                    "Team": t,
                    "Gameweek": "GW14",
                    "Opponent": "OPP",
                    "Location": "H",
                    "FDR": 1150 + idx * 20,
                    "FDR_A": 1070 + idx * 20,
                    "FDR_D": 1150 + idx * 20,
                }
            )
        fixtures_df = pd.DataFrame(rows)
        original_snapshot = fixtures_df.copy()

        ranked = apply_fixture_fdr_ranking(
            fixtures_df, mode="gaussian_per_gw", center=1200.0, scale=90.0
        )

        # Caller DataFrame must remain unmutated
        pd.testing.assert_frame_equal(fixtures_df, original_snapshot)

        # Both FDR_A and FDR_D now share exact 1200.0 mean & identical spread
        self.assertAlmostEqual(float(ranked["FDR_A"].mean()), 1200.0, places=6)
        self.assertAlmostEqual(float(ranked["FDR_D"].mean()), 1200.0, places=6)
        np.testing.assert_allclose(
            ranked["FDR_A"].to_numpy(), ranked["FDR_D"].to_numpy(), atol=1e-6
        )
        # Raw audit columns remain untouched
        np.testing.assert_allclose(
            ranked["FDR_A_Raw"].to_numpy(), fixtures_df["FDR_A"].to_numpy()
        )
        np.testing.assert_allclose(
            ranked["FDR_D_Raw"].to_numpy(), fixtures_df["FDR_D"].to_numpy()
        )

    def test_per_gw_column_independence_vs_window_coupling(self) -> None:
        base_rows = [
            {"Team": "ARS", "Gameweek": "GW14", "FDR_A": 1100, "FDR_D": 1100},
            {"Team": "MCI", "Gameweek": "GW14", "FDR_A": 1200, "FDR_D": 1200},
            {"Team": "LIV", "Gameweek": "GW14", "FDR_A": 1300, "FDR_D": 1300},
            {"Team": "ARS", "Gameweek": "GW15", "FDR_A": 1150, "FDR_D": 1150},
            {"Team": "MCI", "Gameweek": "GW15", "FDR_A": 1200, "FDR_D": 1200},
            {"Team": "LIV", "Gameweek": "GW15", "FDR_A": 1250, "FDR_D": 1250},
        ]
        perturbed_rows = [dict(r) for r in base_rows]
        # Make GW15 brutally hard across all teams
        for r in perturbed_rows[3:]:
            r["FDR_A"] = 1390
            r["FDR_D"] = 1390

        df_base = pd.DataFrame(base_rows)
        df_pert = pd.DataFrame(perturbed_rows)

        # Per-GW mode: GW14 scores MUST be bit-identical despite GW15 perturbation
        pg_base = apply_fixture_fdr_ranking(df_base, mode="gaussian_per_gw")
        pg_pert = apply_fixture_fdr_ranking(df_pert, mode="gaussian_per_gw")
        np.testing.assert_allclose(
            pg_base[pg_base["Gameweek"] == "GW14"]["FDR_A"].to_numpy(),
            pg_pert[pg_pert["Gameweek"] == "GW14"]["FDR_A"].to_numpy(),
            atol=1e-9,
        )

        # Window mode: GW14 scores shift because GW15 moved above GW14 in the pooled window
        win_base = apply_fixture_fdr_ranking(df_base, mode="gaussian_window")
        win_pert = apply_fixture_fdr_ranking(df_pert, mode="gaussian_window")
        self.assertFalse(
            np.allclose(
                win_base[win_base["Gameweek"] == "GW14"]["FDR_A"].to_numpy(),
                win_pert[win_pert["Gameweek"] == "GW14"]["FDR_A"].to_numpy(),
            )
        )

    def test_horizon_trimming_excludes_beyond_window_fixtures(self) -> None:
        players_df = pd.DataFrame(
            [
                {"Surname": "P1", "Team": "Arsenal", "Position": "MID", "PP": 80.0},
                {"Surname": "P2", "Team": "Chelsea", "Position": "MID", "PP": 80.0},
            ]
        )
        base_fx = [
            {"Team": "ARS", "Gameweek": "GW14", "FDR_A": 1100, "FDR_D": 1100},
            {"Team": "CHE", "Gameweek": "GW14", "FDR_A": 1300, "FDR_D": 1300},
        ]
        # Add out-of-horizon GW15 with extreme values while weights only cover 1 GW
        extra_fx = base_fx + [
            {"Team": "ARS", "Gameweek": "GW15", "FDR_A": 1399, "FDR_D": 1399},
            {"Team": "CHE", "Gameweek": "GW15", "FDR_A": 1399, "FDR_D": 1399},
        ]
        res_base = synthesize_omniscient_data(
            players_df,
            pd.DataFrame(base_fx),
            [1.0],
            min_gw=14,
            fdr_ranking_mode="gaussian_window",
        )
        res_extra = synthesize_omniscient_data(
            players_df,
            pd.DataFrame(extra_fx),
            [1.0],
            min_gw=14,
            fdr_ranking_mode="gaussian_window",
        )
        np.testing.assert_allclose(
            res_base["Effective_FDR_Horizon_5GW"].to_numpy(),
            res_extra["Effective_FDR_Horizon_5GW"].to_numpy(),
            atol=1e-9,
        )

    def test_defensive_edge_cases_and_validation(self) -> None:
        # Single row returns raw float unchanged
        s_one = rank_fdr_series(pd.Series([1050]), shape="gaussian")
        self.assertAlmostEqual(float(s_one.iloc[0]), 1050.0, places=6)

        # Constant series returns raw floats unchanged
        s_const = rank_fdr_series(pd.Series([1201, 1201, 1201]), shape="gaussian")
        np.testing.assert_allclose(s_const.to_numpy(), [1201.0, 1201.0, 1201.0])

        # Invalid mode and non-positive scale raise ValueError
        empty_fx = pd.DataFrame(columns=["Team", "Gameweek", "FDR_A", "FDR_D"])
        with self.assertRaises(ValueError):
            apply_fixture_fdr_ranking(empty_fx, mode="bogus_mode")
        with self.assertRaises(ValueError):
            apply_fixture_fdr_ranking(empty_fx, mode="gaussian_per_gw", scale=0.0)
        with self.assertRaises(ValueError):
            rank_fdr_series(pd.Series([1100, 1300]), shape="gaussian", scale=-10.0)

        # Config extractor safely recovers defaults on bad inputs
        mode, center, scale = extract_fdr_ranking_params(
            {
                "fdr_ranking_mode": "invalid",
                "fdr_rank_center": "bad",
                "fdr_rank_scale": -5,
            }
        )
        self.assertEqual(mode, "gaussian_per_gw")
        self.assertEqual(center, 1200.0)
        self.assertEqual(scale, 90.0)

    def test_synthesize_and_scenario_forge_integration_on_gw14(self) -> None:
        if not os.path.exists("gw14/fpl_master_database_prophetic.csv"):
            raise unittest.SkipTest("Missing gw14 test fixtures")

        players_df = pd.read_csv("gw14/fpl_master_database_prophetic.csv")
        fixtures_df = pd.read_csv("gw14/fixtures.csv")
        weights = [1.0, 0.35, 0.15, 0.05, 0.02]

        ranked_df = synthesize_omniscient_data(
            players_df,
            fixtures_df,
            weights,
            min_gw=14,
            fdr_ranking_mode="gaussian_per_gw",
            fdr_rank_center=1200.0,
            fdr_rank_scale=90.0,
        )
        raw_df = synthesize_omniscient_data(
            players_df,
            fixtures_df,
            weights,
            min_gw=14,
            fdr_ranking_mode="raw",
        )

        # Audit column matches raw synthesis exactly
        np.testing.assert_allclose(
            ranked_df["Raw_Effective_FDR_Horizon_5GW"].to_numpy(),
            raw_df["Effective_FDR_Horizon_5GW"].to_numpy(),
            atol=1e-9,
        )
        # Ranked values differ from raw and remain bounded in plausible FPL range
        self.assertFalse(
            np.allclose(
                ranked_df["Effective_FDR_Horizon_5GW"].to_numpy(),
                raw_df["Effective_FDR_Horizon_5GW"].to_numpy(),
            )
        )
        self.assertGreater(float(ranked_df["Effective_FDR_Horizon_5GW"].min()), 950.0)
        self.assertLess(float(ranked_df["Effective_FDR_Horizon_5GW"].max()), 1450.0)

        # Verify Scenario Forge propagates ranking mode identically
        scenarios = [create_scenario("exponential", 0.5)]
        with tempfile.TemporaryDirectory() as tmpdir:
            report_ranked = run_scenario_matrix(
                gameweek_dir="gw14",
                scenarios=scenarios,
                output_path=os.path.join(tmpdir, "forge_ranked.md"),
                fdr_ranking_mode="gaussian_per_gw",
            )
            report_raw = run_scenario_matrix(
                gameweek_dir="gw14",
                scenarios=scenarios,
                output_path=os.path.join(tmpdir, "forge_raw.md"),
                fdr_ranking_mode="raw",
            )

        self.assertEqual(report_ranked.successful_solves, 1)
        self.assertEqual(report_raw.successful_solves, 1)
        sol_ranked = report_ranked.solutions[scenarios[0].name]
        sol_raw = report_raw.solutions[scenarios[0].name]
        self.assertIn("Raw_Effective_FDR_Horizon_5GW", sol_ranked.enriched_df.columns)
        self.assertNotAlmostEqual(sol_ranked.total_score, sol_raw.total_score, places=2)


if __name__ == "__main__":
    unittest.main()
