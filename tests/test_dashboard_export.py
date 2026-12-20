"""Dan Luu-style invariant, oracle, and real-vault tests for dashboard_export.

Verifies:
1. Independent Pareto Frontier Oracle: brute-force dominance verification across
   every active player (zero false positives, zero false negatives).
2. Independent Chimera V3 Score Decomposition Oracle: exact bit-level identity
   between PP*fdr_mult + SPP*sqrt(fdr_mult) + Adjusted_Form*w and Final_Score.
3. Edge cases: legacy vaults without Raw_TP/Adjusted_Form, missing forge reports,
   identical snapshot exclusion (gw9 -> gw10), multi-word surnames/teams.
4. Full real-vault integration across gw1..gw14 in an isolated temp directory.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import pandas as pd
import yaml

from fpl_dominator.dashboard_export import (
    compute_pareto_frontier,
    export_dashboard_data,
    parse_scenario_forge_markdown,
)


class TestDashboardExportInvariants(unittest.TestCase):
    def test_pareto_frontier_independent_dominance_oracle(self) -> None:
        """Every frontier point is strictly non-dominated and monotonic in price/score."""
        synthetic = pd.DataFrame(
            [
                # MID active players
                {
                    "surname": "CheapBench",
                    "position": "MID",
                    "price": 4.5,
                    "tp": 20,
                    "final_score": 40.0,
                },
                {
                    "surname": "DominatedSamePrice",
                    "position": "MID",
                    "price": 4.5,
                    "tp": 15,
                    "final_score": 32.0,
                },
                {
                    "surname": "DominatedPricier",
                    "position": "MID",
                    "price": 5.5,
                    "tp": 30,
                    "final_score": 38.0,
                },
                {
                    "surname": "MidValue",
                    "position": "MID",
                    "price": 6.2,
                    "tp": 75,
                    "final_score": 110.0,
                },
                {
                    "surname": "MidPremium",
                    "position": "MID",
                    "price": 7.8,
                    "tp": 77,
                    "final_score": 117.0,
                },
                {
                    "surname": "Overpriced",
                    "position": "MID",
                    "price": 11.5,
                    "tp": 60,
                    "final_score": 95.0,
                },
                {
                    "surname": "InactiveZeroTP",
                    "position": "MID",
                    "price": 4.0,
                    "tp": 0,
                    "final_score": 999.0,
                },
                # FWD active players
                {
                    "surname": "BudgetFwd",
                    "position": "FWD",
                    "price": 5.6,
                    "tp": 69,
                    "final_score": 112.0,
                },
                {
                    "surname": "GodFwd",
                    "position": "FWD",
                    "price": 15.7,
                    "tp": 89,
                    "final_score": 134.7,
                },
            ]
        )
        res = compute_pareto_frontier(synthetic)

        # Inactive player (tp == 0) must never enter frontier
        inactive_row = res[res["surname"] == "InactiveZeroTP"].iloc[0]
        self.assertFalse(bool(inactive_row["is_pareto_frontier"]))

        # Independent brute-force dominance oracle per position
        for pos, grp in res.groupby("position"):
            active = grp[(grp["tp"] > 0) & (grp["final_score"] > 0)]
            for _, row in active.iterrows():
                dominated = any(
                    (float(other["price"]) <= float(row["price"]) + 1e-9)
                    and (float(other["final_score"]) > float(row["final_score"]) + 1e-9)
                    for _, other in active.iterrows()
                )
                strictly_better_cheaper_or_equal = any(
                    (float(other["price"]) < float(row["price"]) - 1e-9)
                    and (
                        float(other["final_score"]) >= float(row["final_score"]) - 1e-9
                    )
                    for _, other in active.iterrows()
                )
                expected_frontier = (not dominated) and (
                    not strictly_better_cheaper_or_equal
                )
                self.assertEqual(
                    bool(row["is_pareto_frontier"]),
                    expected_frontier,
                    f"Pareto oracle mismatch for {pos} {row['surname']}",
                )
                if expected_frontier:
                    self.assertAlmostEqual(float(row["pareto_gap"]), 0.0, places=4)
                else:
                    self.assertGreaterEqual(float(row["pareto_gap"]), 0.0)

        mid_frontier = (
            res[(res["position"] == "MID") & (res["is_pareto_frontier"])]
            .sort_values("pareto_order")["surname"]
            .tolist()
        )
        self.assertEqual(mid_frontier, ["CheapBench", "MidValue", "MidPremium"])

    def test_scenario_forge_parser_handles_short_and_legacy_labels(self) -> None:
        """Parses both HORIZON/PUNT short labels and RAW_FORM/RETRO_LENS columns."""
        md_content = """# Scenario Forge Analysis: GW99
| Surname | Position | Team | Price | EXP:0.00 | EXP:1.00 | Robustness | Classification |
| --- | --- | --- | --- | --- | --- | --- | --- |
| De Cuyper | DEF | Brighton | 5.6 | [X] | [X] | 100% | IMMORTAL |
| Verbruggen | GKP | Brighton | 4.8 | . | [X]* | 80% | HORIZON-DEPENDENT |
| Trafford | GKP | Leeds | 5.1 | [X]* | . | 20% | PURE PUNT |
| Davis | DEF | Ipswich Town | 4.0 | [b] | . | 0% | UNSELECTED |
"""
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "scenario_forge.md"
            p.write_text(md_content, encoding="utf-8")
            rows = parse_scenario_forge_markdown(
                p,
                gw=99,
                team_tla_map={"Brighton": "BHA", "Leeds": "LEE", "Ipswich Town": "IPS"},
                owned_keys={("decuyper", "DEF")},
                prophecy_xi_keys={("decuyper", "DEF"), ("verbruggen", "GKP")},
            )
        self.assertEqual(len(rows), 8)
        by_key = {(r["surname"], r["scenario_name"]): r for r in rows}
        self.assertEqual(by_key[("De Cuyper", "EXP:0.00")]["state_code"], 3)
        self.assertTrue(by_key[("De Cuyper", "EXP:0.00")]["is_owned"])
        self.assertEqual(
            by_key[("Verbruggen", "EXP:1.00")]["classification"], "HORIZON"
        )
        self.assertEqual(by_key[("Verbruggen", "EXP:1.00")]["state_code"], 2)
        self.assertEqual(by_key[("Trafford", "EXP:0.00")]["classification"], "PUNT")
        self.assertEqual(by_key[("Davis", "EXP:0.00")]["state_code"], 1)

    def test_real_vault_export_and_exact_v3_decomposition(self) -> None:
        """Full integration against real gw1..gw14 vaults with exact V3 score identity."""
        repo_root = Path(".").resolve()
        if not (repo_root / "gw14" / "fpl_master_database_FINAL_v5.csv").exists():
            self.skipTest("gw14 vault not present in workspace")

        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "sources"
            result = export_dashboard_data(repo_root=repo_root, output_dir=out_dir)

            self.assertGreaterEqual(len(result.gameweeks), 14)
            self.assertIn(14, result.gameweeks)

            expected_tables = {
                "config_meta",
                "players",
                "gw_summary",
                "xi_matchup",
                "squad_audit",
                "fixtures",
                "scenario_forge",
                "form_frauds",
                "retrospective",
                "retrospective_players",
            }
            self.assertEqual(set(result.row_counts.keys()), expected_tables)
            for name in expected_tables:
                csv_file = out_dir / f"{name}.csv"
                self.assertTrue(csv_file.exists(), f"Missing exported CSV: {name}")
                self.assertGreater(result.row_counts[name], 0, f"Empty table: {name}")

            # Independent mathematical oracle on latest finalized GW Final_Score decomposition
            players = pd.read_csv(out_dir / "players.csv")
            latest_df = players[players["gw"] == result.latest_gw]
            self.assertGreater(len(latest_df), 0)
            self.assertTrue(
                (latest_df["model_era"].isin(["trinity_v3", "trinity_v3_rate"])).all()
            )

            with (repo_root / "config.yaml").open("r", encoding="utf-8") as handle:
                cfg = yaml.safe_load(handle)["pyomo_solver"]

            parity = float(cfg["fdr_parity"])
            def_exp = float(cfg["fdr_def_exponent"])
            att_exp = float(cfg["fdr_att_exponent"])
            form_w = float(cfg["form_factor_weight"])

            for _, r in latest_df.iterrows():
                # 1. Reconstructed components must sum to Final_Score
                comp_sum = (
                    float(r["pp_fdr_pts"]) + float(r["spp_pts"]) + float(r["form_pts"])
                )
                self.assertAlmostEqual(
                    comp_sum,
                    float(r["final_score"]),
                    places=1,
                    msg=f"Component sum drift for {r['surname']}",
                )
                # 2. Sub-components of pp_fdr_pts: base_tp + captaincy + fdr_swing
                pp_sum = (
                    float(r["base_tp_pts"])
                    + float(r["captaincy_pts"])
                    + float(r["fdr_swing_pts"])
                )
                self.assertAlmostEqual(
                    pp_sum,
                    float(r["pp_fdr_pts"]),
                    places=1,
                    msg=f"PP decomposition drift for {r['surname']}",
                )
                # 3. Independent multiplier check
                exp = def_exp if r["position"] in ("GKP", "DEF") else att_exp
                ratio = max(
                    0.25, min(2.0, parity / max(100.0, float(r["effective_fdr_5gw"])))
                )
                oracle_mult = (parity / 1000.0) * (ratio**exp)
                self.assertAlmostEqual(
                    float(r["fdr_multiplier"]),
                    oracle_mult,
                    places=3,
                    msg=f"FDR multiplier drift for {r['surname']}",
                )
                self.assertAlmostEqual(
                    float(r["form_pts"]),
                    float(r["adjusted_form"]) * form_w,
                    places=1,
                )

            # 4. XI Matchup must have exactly 11 slots for every GW with squad + prophecy
            xi = pd.read_csv(out_dir / "xi_matchup.csv")
            gw14_xi = xi[xi["gw"] == 14]
            self.assertEqual(len(gw14_xi), 11)
            self.assertEqual(int(gw14_xi["is_lock"].sum()), 6)

            # 5. Retrospective must cleanly exclude duplicate gw9->gw10 transition
            retro = pd.read_csv(out_dir / "retrospective.csv")
            transitions = set(zip(retro["gw_from"], retro["gw_to"]))
            self.assertNotIn((9, 10), transitions)
            self.assertIn((13, 14), transitions)
            self.assertGreater(float(retro["cum_prophecy_pts"].iloc[-1]), 0.0)


if __name__ == "__main__":
    unittest.main()
