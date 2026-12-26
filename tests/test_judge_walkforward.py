"""Dan Luu style unit tests for the upgraded multi-horizon external judge (v2)."""

from __future__ import annotations

import unittest

import pandas as pd

from scripts.judge_walkforward import (
    ARCHIVE_1GW,
    CURRENT_1GW,
    compute_composite_score,
    compute_spearman_rho,
    compute_top_k_mean,
    extract_gw_num,
    mask_archive_form_artifacts,
    normalize_key,
)


class TestJudgeWalkforwardV2(unittest.TestCase):
    def test_nfkd_key_normalization_matches_accents(self) -> None:
        self.assertEqual(
            normalize_key("Guéhi", "Crystal Palace"),
            normalize_key("Guehi", "Crystal Palace"),
        )
        self.assertEqual(
            normalize_key("  Muñoz ", "CRYSTAL PALACE "),
            ("munoz", "crystal palace"),
        )

    def test_extract_gw_num(self) -> None:
        self.assertEqual(extract_gw_num("gw16"), 16)
        self.assertEqual(extract_gw_num("archive/2025-26/gw10"), 10)
        self.assertIsNone(extract_gw_num("temp/misc"))

    def test_contaminated_transitions_excluded(self) -> None:
        self.assertNotIn(("gw8", "gw9"), CURRENT_1GW)
        self.assertNotIn(("gw9", "gw10"), CURRENT_1GW)
        self.assertIn(("gw14", "gw15"), CURRENT_1GW)
        self.assertIn(("gw15", "gw16"), CURRENT_1GW)
        self.assertIn(("gw16", "gw17"), CURRENT_1GW)
        self.assertNotIn(("archive/2025-26/gw10", "archive/2025-26/gw11"), ARCHIVE_1GW)
        self.assertIn(("archive/2025-26/gw11", "archive/2025-26/gw12"), ARCHIVE_1GW)

    def test_mask_archive_form_artifacts_preserves_current_season(self) -> None:
        df = pd.DataFrame(
            [
                {"Surname": "Clean", "TP": 40.0, "Form_Factor": 9.0},
                {"Surname": "Buggy", "TP": 82.0, "Form_Factor": 82.0},
                {"Surname": "LowTP", "TP": 10.0, "Form_Factor": 10.0},
            ]
        )
        # Current season untouched
        curr_df, curr_masked = mask_archive_form_artifacts(df, "gw15")
        self.assertEqual(curr_masked, 0)
        self.assertEqual(float(curr_df.loc[1, "Form_Factor"]), 82.0)

        # Archive masks only Form_Factor == TP when TP > 15
        arch_df, arch_masked = mask_archive_form_artifacts(df, "archive/2025-26/gw15")
        self.assertEqual(arch_masked, 1)
        self.assertEqual(float(arch_df.loc[0, "Form_Factor"]), 9.0)
        self.assertEqual(float(arch_df.loc[1, "Form_Factor"]), 0.0)
        self.assertEqual(float(arch_df.loc[2, "Form_Factor"]), 10.0)
        # Caller DataFrame unmutated
        self.assertEqual(float(df.loc[1, "Form_Factor"]), 82.0)

    def test_spearman_rho_and_tie_aware_top_k_oracle(self) -> None:
        preds = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0])
        actuals = pd.Series([10.0, 20.0, 30.0, 40.0, 50.0])
        self.assertAlmostEqual(compute_spearman_rho(preds, actuals), 1.0, places=6)
        self.assertAlmostEqual(compute_spearman_rho(preds, -actuals), -1.0, places=6)
        # Constant vector safely returns 0.0
        self.assertEqual(compute_spearman_rho(pd.Series([1.0, 1.0, 1.0]), actuals), 0.0)

        # Tie-aware Top-2: 1 item strictly above cutoff (score 5 -> 20 pts),
        # 2 items tied at cutoff (score 3 -> 4 & 10 pts, avg = 7.0) => (20 + 7) / 2 = 13.5
        t_preds = pd.Series([1.0, 3.0, 3.0, 5.0])
        t_acts = pd.Series([100.0, 4.0, 10.0, 20.0])
        self.assertAlmostEqual(compute_top_k_mean(t_preds, t_acts, k=2), 13.5, places=6)

    def test_composite_score_monotonic_and_balanced(self) -> None:
        base = compute_composite_score(50.0, 4.0, 0.45)
        self.assertAlmostEqual(base, 0.50 * 50.0 + 0.35 * 48.0 + 0.15 * 45.0, places=4)
        self.assertGreater(compute_composite_score(51.0, 4.0, 0.45), base)
        self.assertGreater(compute_composite_score(50.0, 4.2, 0.45), base)
        self.assertGreater(compute_composite_score(50.0, 4.0, 0.48), base)


if __name__ == "__main__":
    unittest.main()
