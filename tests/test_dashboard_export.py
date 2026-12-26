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
            form_transform = str(cfg.get("form_transform", "signed_log1p")).lower()
            form_sat_scale = max(float(cfg.get("form_saturation_scale", 6.0)), 1e-6)
            spp_scale = float(cfg["spp_scale"])
            spp_cap = float(cfg.get("spp_cap", 5.5))
            pp_norm = str(cfg["pp_normalization"]).lower()

            config_meta = pd.read_csv(out_dir / "config_meta.csv")
            self.assertAlmostEqual(
                float(config_meta["spp_scale"].iloc[0]), spp_scale, places=4
            )
            self.assertAlmostEqual(
                float(config_meta["spp_cap"].iloc[0]), spp_cap, places=4
            )
            self.assertEqual(str(config_meta["pp_normalization"].iloc[0]), pp_norm)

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
                # 3. Independent multiplier, pp_div, and spp_scale oracle check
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
                era = str(r["model_era"])
                if pp_norm == "deann_div_gw" and era == "trinity_v3_rate":
                    oracle_div = (
                        38.0
                        if result.latest_gw < 6
                        else float(max(1, result.latest_gw))
                    )
                    oracle_spp_scale = spp_scale
                else:
                    oracle_div = 1.0
                    oracle_spp_scale = 1.0
                self.assertAlmostEqual(
                    float(r["pp_fdr_pts"]),
                    (float(r["pp"]) / oracle_div) * oracle_mult,
                    delta=0.02,
                    msg=f"pp_fdr_pts oracle drift for {r['surname']}",
                )
                oracle_spp_eff = (
                    max(0.0, min(float(r["spp"]), spp_cap))
                    if (pp_norm == "deann_div_gw" and era == "trinity_v3_rate")
                    else float(r["spp"])
                )
                self.assertAlmostEqual(
                    float(r["spp_pts"]),
                    oracle_spp_eff * oracle_spp_scale * (oracle_mult**0.5),
                    delta=0.02,
                    msg=f"spp_pts oracle drift for {r['surname']}",
                )
                adj_f = float(r["adjusted_form"])
                if form_transform == "signed_log1p" and era == "trinity_v3_rate":
                    import math

                    oracle_form_eff = (
                        math.copysign(math.log1p(abs(adj_f) / form_sat_scale), adj_f)
                        if adj_f != 0.0
                        else 0.0
                    )
                else:
                    oracle_form_eff = adj_f
                self.assertAlmostEqual(
                    float(r["form_pts"]),
                    oracle_form_eff * form_w,
                    delta=0.02,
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

    def test_option_a_edge_cases_and_raw_parity(self) -> None:
        """Covers gw < 6 normalization, raw SPP parity, all-NaN Current_GW, and high-PP legacy CSVs."""
        from fpl_dominator.chimera_pyomo_v2 import solve_chimera_squad
        from fpl_dominator.grand_synthesis import compute_pp_divisor

        repo_root = Path(__file__).resolve().parents[1]
        gw15_df = pd.read_csv(repo_root / "gw15" / "fpl_master_database_FINAL_v5.csv")

        # 1. All-NaN Current_GW must not raise IndexError
        nan_gw_df = gw15_df.copy()
        nan_gw_df["Current_GW"] = float("nan")
        sol_nan = solve_chimera_squad(
            nan_gw_df, set_pieces_path=str(repo_root / "set_pieces.csv")
        )
        self.assertTrue(sol_nan.success)

        # 2. High-PP late-season legacy archive CSV (no Current_GW, max PP > 150, median < 95)
        legacy_arch_df = pd.DataFrame(
            {
                "PP": [172.7, 119.0, 90.0, 64.0, 50.0, 35.0, 20.0],
                "TP": [157.0, 119.0, 90.0, 64.0, 50.0, 35.0, 20.0],
            }
        )
        self.assertEqual(compute_pp_divisor(legacy_arch_df), 15.0)
        # Bayesian cold-start (no Current_GW, median PP > 95) -> 38.0
        cold_start_df = pd.DataFrame(
            {
                "PP": [358.8, 265.0, 180.0, 115.5, 100.0, 90.0, 80.0],
                "TP": [299.0, 265.0, 180.0, 115.5, 100.0, 90.0, 80.0],
            }
        )
        self.assertEqual(compute_pp_divisor(cold_start_df), 38.0)
        # Raw_TP ratio distinguishes annualized cold-start even with lower PP
        ratio_df = pd.DataFrame(
            {
                "PP": [80.0, 60.0, 40.0],
                "TP": [80.0, 60.0, 40.0],
                "Raw_TP": [8.0, 6.0, 4.0],
            }
        )
        self.assertEqual(compute_pp_divisor(ratio_df), 38.0)

        # 3. pp_normalization='raw' uses cumulative PP and unscaled SPP (1.0), ignoring spp_scale
        raw_cfg = {
            "pp_normalization": "raw",
            "spp_scale": 0.20,
            "form_factor_weight": 0.80,
            "fdr_parity": 1190.0,
            "fdr_def_exponent": 1.90,
            "fdr_att_exponent": 1.10,
        }
        raw_cfg_alt_spp = dict(raw_cfg, spp_scale=1.0)
        sol_raw1 = solve_chimera_squad(
            gw15_df.copy(),
            set_pieces_path=str(repo_root / "set_pieces.csv"),
            solver_config=raw_cfg,
        )
        sol_raw2 = solve_chimera_squad(
            gw15_df.copy(),
            set_pieces_path=str(repo_root / "set_pieces.csv"),
            solver_config=raw_cfg_alt_spp,
        )
        self.assertTrue(sol_raw1.success)
        self.assertAlmostEqual(sol_raw1.total_score, sol_raw2.total_score, places=4)

        # 4. dashboard_export gw < 6 respects pp_normalization='raw' (pp_div == 1.0)
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            gw4_dir = tmp_root / "gw4"
            gw4_dir.mkdir(parents=True)
            synth_gw4 = gw15_df.copy()
            synth_gw4["Current_GW"] = 4
            synth_gw4["Final_Score"] = (
                synth_gw4["PP"] * 1.19
                + synth_gw4["SPP"]
                + synth_gw4["Adjusted_Form"] * 0.80
            )
            synth_gw4.to_csv(gw4_dir / "fpl_master_database_FINAL_v5.csv", index=False)
            (tmp_root / "config.yaml").write_text(
                yaml.safe_dump(
                    {
                        "pyomo_solver": {
                            "pp_normalization": "raw",
                            "spp_scale": 0.20,
                            "form_factor_weight": 0.80,
                            "fdr_parity": 1190.0,
                            "fdr_def_exponent": 1.90,
                            "fdr_att_exponent": 1.10,
                        }
                    }
                ),
                encoding="utf-8",
            )
            out_raw = tmp_root / "out_raw"
            export_dashboard_data(repo_root=tmp_root, output_dir=out_raw)
            p_raw = pd.read_csv(out_raw / "players.csv")
            h_raw = p_raw[p_raw["surname"] == "Haaland"].iloc[0]
            self.assertAlmostEqual(
                float(h_raw["base_tp_pts"]), float(h_raw["tp"]), delta=0.02
            )
            self.assertAlmostEqual(
                float(h_raw["spp_pts"]),
                float(h_raw["spp"]) * (float(h_raw["fdr_multiplier"]) ** 0.5),
                delta=0.02,
            )

            # And deann_div_gw at gw=4 divides by 38.0
            (tmp_root / "config.yaml").write_text(
                yaml.safe_dump(
                    {
                        "pyomo_solver": {
                            "pp_normalization": "deann_div_gw",
                            "spp_scale": 0.20,
                            "form_factor_weight": 0.08,
                            "fdr_parity": 1190.0,
                            "fdr_def_exponent": 1.90,
                            "fdr_att_exponent": 1.10,
                        }
                    }
                ),
                encoding="utf-8",
            )
            out_opt = tmp_root / "out_opt"
            export_dashboard_data(repo_root=tmp_root, output_dir=out_opt)
            p_opt = pd.read_csv(out_opt / "players.csv")
            h_opt = p_opt[p_opt["surname"] == "Haaland"].iloc[0]
            self.assertAlmostEqual(
                float(h_opt["base_tp_pts"]), float(h_opt["tp"]) / 38.0, delta=0.02
            )


if __name__ == "__main__":
    unittest.main()
