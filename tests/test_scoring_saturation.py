"""Dan Luu tests for Round 2 champion ad529e2 (signed_log1p form + capped SPP)."""

from __future__ import annotations

import math
import unittest

import pandas as pd

from fpl_dominator.chimera_pyomo_v2 import solve_chimera_squad
from fpl_dominator.grand_synthesis import compute_positional_fdr_multiplier


def _make_synthetic_pool() -> pd.DataFrame:
    """Builds a valid 16-player pool with neutral FDR and explicit SPP/form extremes."""
    rows = [
        ("G1", "Arsenal", "ARS", "GKP", 4.5, 60.0, 0.0, 0.0),
        ("G2", "Burnley", "BUR", "GKP", 4.0, 20.0, 0.0, 0.0),
        ("D1", "Arsenal", "ARS", "DEF", 5.0, 65.0, 0.0, 6.0),
        ("D2", "Chelsea", "CHE", "DEF", 5.0, 65.0, 0.0, 6.0),
        ("D3", "Everton", "EVE", "DEF", 5.0, 65.0, 0.0, 6.0),
        ("D4", "Fulham", "FUL", "DEF", 4.5, 40.0, 0.0, 0.0),
        ("D5", "Leeds", "LEE", "DEF", 4.0, 20.0, 0.0, 0.0),
        ("M1", "Man City", "MCI", "MID", 7.0, 80.0, 5.5, 6.0),
        ("M2", "Liverpool", "LIV", "MID", 7.0, 80.0, 10.0, 6.0),
        ("M3", "Spurs", "TOT", "MID", 6.5, 60.0, 0.0, 24.0),
        ("M4", "Newcastle", "NEW", "MID", 6.5, 60.0, 0.0, -6.0),
        ("M5", "Brighton", "BHA", "MID", 5.0, 40.0, 0.0, 0.0),
        ("M6", "Brentford", "BRE", "MID", 4.5, 20.0, 0.0, 0.0),
        ("F1", "Bournemouth", "BOU", "FWD", 7.0, 75.0, 5.5, 12.0),
        ("F2", "Hull City", "HUL", "FWD", 5.5, 50.0, -2.0, 0.0),
        ("F3", "Ipswich Town", "IPS", "FWD", 4.5, 20.0, 0.0, 0.0),
    ]
    return pd.DataFrame(
        [
            {
                "Surname": name,
                "Team": team,
                "Team_TLA": tla,
                "Position": pos,
                "Price": price,
                "PP": pp,
                "SPP": spp,
                "Adjusted_Form": form,
                "Form_Factor": form,
                "Effective_FDR_Horizon_5GW": 1190.0,
                "Current_GW": 17,
            }
            for name, team, tla, pos, price, pp, spp, form in rows
        ]
    )


class TestScoringSaturationInvariants(unittest.TestCase):
    def test_signed_log1p_and_spp_cap_match_independent_oracle(self) -> None:
        pool = _make_synthetic_pool()
        cfg = {
            "pp_normalization": "deann_div_gw",
            "form_model": "retrospective",
            "form_transform": "signed_log1p",
            "form_saturation_scale": 6.0,
            "form_factor_weight": 0.95,
            "spp_scale": 0.75,
            "spp_cap": 5.5,
            "fdr_parity": 1190.0,
            "fdr_def_exponent": 1.90,
            "fdr_att_exponent": 1.10,
            "red_zone_threshold": 1250.0,
            "red_zone_limit": 2,
        }
        sol = solve_chimera_squad(pool, solver_config=cfg)
        self.assertTrue(sol.success)
        df = sol.enriched_df.set_index("Surname")

        fdr_mult = float(
            compute_positional_fdr_multiplier(
                pool.iloc[[0]], parity=1190.0, def_exponent=1.90, att_exponent=1.10
            ).iloc[0]
        )
        # SPP=10.0 (M2) must score identically to SPP=5.5 (M1) under spp_cap=5.5
        self.assertAlmostEqual(
            float(df.loc["M1", "Final_Score"]),
            float(df.loc["M2", "Final_Score"]),
            places=6,
        )
        # Negative SPP (F2=-2.0) must clamp to 0.0
        expected_f2 = (50.0 / 17.0) * fdr_mult
        self.assertAlmostEqual(
            float(df.loc["F2", "Final_Score"]), expected_f2, places=6
        )

        # Independent signed_log1p math check for hot streak (M3=+24) & cold (-6)
        expected_m3 = (60.0 / 17.0) * fdr_mult + 0.95 * math.log1p(24.0 / 6.0)
        expected_m4 = (60.0 / 17.0) * fdr_mult - 0.95 * math.log1p(6.0 / 6.0)
        self.assertAlmostEqual(
            float(df.loc["M3", "Final_Score"]), expected_m3, places=6
        )
        self.assertAlmostEqual(
            float(df.loc["M4", "Final_Score"]), expected_m4, places=6
        )

        # Concave damping: 4x form (24 vs 6) yields < 3x the form bonus
        bonus_6 = math.log1p(6.0 / 6.0)
        bonus_24 = math.log1p(24.0 / 6.0)
        self.assertLess(bonus_24, 3.0 * bonus_6)

    def test_missing_form_columns_archive_fallback(self) -> None:
        pool = _make_synthetic_pool().drop(columns=["Adjusted_Form", "Form_Factor"])
        sol = solve_chimera_squad(
            pool,
            solver_config={
                "form_transform": "signed_log1p",
                "form_factor_weight": 0.95,
                "spp_scale": 0.75,
                "spp_cap": 5.5,
            },
        )
        self.assertTrue(sol.success)
        df = sol.enriched_df.set_index("Surname")
        # With zero form columns, M3 and M4 (equal PP/SPP/FDR) must tie identically
        self.assertAlmostEqual(
            float(df.loc["M3", "Final_Score"]),
            float(df.loc["M4", "Final_Score"]),
            places=6,
        )

    def test_linear_transform_opt_out_preserved(self) -> None:
        pool = _make_synthetic_pool()
        sol = solve_chimera_squad(
            pool,
            solver_config={
                "form_transform": "linear",
                "form_factor_weight": 0.10,
                "spp_scale": 0.75,
                "spp_cap": 5.5,
                "fdr_parity": 1190.0,
            },
        )
        self.assertTrue(sol.success)
        df = sol.enriched_df.set_index("Surname")
        expected_m3 = (60.0 / 17.0) * 1.19 + 0.10 * 24.0
        self.assertAlmostEqual(
            float(df.loc["M3", "Final_Score"]), expected_m3, places=6
        )


if __name__ == "__main__":
    unittest.main()
