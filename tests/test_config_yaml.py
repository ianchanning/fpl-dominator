"""Tests validating the structure and invariants of config.yaml."""

import os
import unittest

import yaml


class TestConfigYaml(unittest.TestCase):
    """Validate that config.yaml parses cleanly and satisfies solver invariants."""

    @classmethod
    def setUpClass(cls) -> None:
        config_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config.yaml"
        )
        with open(config_path, "r", encoding="utf-8") as f:
            cls.config = yaml.safe_load(f)

    def test_top_level_sections_present(self) -> None:
        for section in ("enrich_insight", "pyomo_solver", "temporal_discounting"):
            self.assertIn(section, self.config)
            self.assertIsInstance(self.config[section], dict)

    def test_enrich_insight_values(self) -> None:
        insight = self.config["enrich_insight"]
        self.assertIsInstance(insight["form_lookback_weeks"], int)
        self.assertGreater(insight["form_lookback_weeks"], 0)
        tiers = insight["captaincy_tiers"]
        self.assertIsInstance(tiers, dict)
        for tier_name, tier_cfg in tiers.items():
            self.assertIn("players", tier_cfg, f"Missing players in {tier_name}")
            self.assertIn(
                "coefficient", tier_cfg, f"Missing coefficient in {tier_name}"
            )
            self.assertGreater(tier_cfg["coefficient"], 0)

    def test_pyomo_solver_values(self) -> None:
        solver = self.config["pyomo_solver"]
        self.assertGreaterEqual(solver["thrift_factor"], 0.0)
        self.assertGreaterEqual(solver["bench_potency_epsilon"], 0.0)
        self.assertGreaterEqual(solver["form_factor_weight"], 0.0)
        self.assertIn(solver["form_model"], ("retrospective", "raw"))
        self.assertGreater(solver["red_zone_threshold"], 0)
        self.assertIsInstance(solver["red_zone_limit"], int)
        self.assertGreaterEqual(solver["red_zone_limit"], 0)
        self.assertLessEqual(solver["red_zone_limit"], 11)

        spp = solver["spp_scores"]
        for category in (
            "Penalties",
            "Direct Free Kicks",
            "Corners & Indirect Free Kicks",
        ):
            self.assertIn(category, spp)
            self.assertGreaterEqual(
                spp[category]["primary"], spp[category]["secondary"]
            )

    def test_temporal_discounting_weights(self) -> None:
        weights = self.config["temporal_discounting"]["fixture_weights"]
        self.assertIsInstance(weights, list)
        self.assertEqual(len(weights), 5)
        self.assertTrue(all(isinstance(w, (int, float)) and w >= 0 for w in weights))
