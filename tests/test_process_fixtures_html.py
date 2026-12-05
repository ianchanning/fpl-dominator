"""Unit tests for canonical FDR polarity in process_fixtures_html.py."""

import os
import tempfile
import unittest

from fpl_dominator.process_fixtures_html import parse_fixture_html, rgb_to_fdr


class TestProcessFixturesHtml(unittest.TestCase):
    """Verify both grayscale and pastel RGB ticker cells produce higher=harder FDR."""

    def test_grayscale_rgb_to_fdr_preserved(self) -> None:
        self.assertEqual(rgb_to_fdr("147, 147, 147"), 1165)
        self.assertEqual(rgb_to_fdr("127, 127, 127"), 1201)
        # Harder grayscale (darker) > easier grayscale (lighter)
        self.assertGreater(rgb_to_fdr("85, 85, 85"), rgb_to_fdr("170, 170, 170"))

    def test_color_rgb_to_fdr_canonical_higher_is_harder(self) -> None:
        hard_ars = rgb_to_fdr("253, 39, 92")
        hard_mci = rgb_to_fdr("248, 85, 126")
        neutral_eve = rgb_to_fdr("231, 231, 231")
        easy_ips = rgb_to_fdr("76, 245, 157")

        self.assertGreater(hard_ars, hard_mci)
        self.assertGreater(hard_mci, neutral_eve)
        self.assertGreater(neutral_eve, easy_ips)
        self.assertEqual(neutral_eve, 1201)
        self.assertGreater(hard_ars, 1350)
        self.assertLess(easy_ips, 1080)

    def test_parse_fixture_html_detects_color_theme(self) -> None:
        html = """
        <div class="advanced-ticker">
          <button class="gw-header-btn">GW14</button>
          <button class="gw-header-btn">GW15</button>
          <div class="team-row">
            <span class="team-name">BRE</span>
            <div class="fixture-cell home" style="background-color: rgb(240, 151, 174); color: rgb(34, 32, 32);">MCI</div>
            <div class="fixture-cell" style="background-color: rgb(76, 245, 157); color: rgb(34, 32, 32);">IPS</div>
          </div>
        </div>
        """
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "fixtures_5w.html")
            with open(path, "w", encoding="utf-8") as f:
                f.write(html)
            df = parse_fixture_html(path, "FDR")

        self.assertEqual(len(df), 2)
        mci_fdr = int(df.loc[df["Opponent"] == "MCI", "FDR"].iloc[0])
        ips_fdr = int(df.loc[df["Opponent"] == "IPS", "FDR"].iloc[0])
        self.assertGreater(mci_fdr, 1250)
        self.assertLess(ips_fdr, 1100)
        self.assertGreater(mci_fdr, ips_fdr)

    def test_synthesize_omniscient_filters_stale_past_gw(self) -> None:
        import pandas as pd

        from fpl_dominator.grand_synthesis import synthesize_omniscient_data

        players_df = pd.DataFrame(
            [{"Surname": "Saka", "Team": "Arsenal", "Position": "MID", "PP": 100.0}]
        )
        fixtures_df = pd.DataFrame(
            [
                {
                    "Team": "ARS",
                    "Gameweek": "GW13",
                    "Opponent": "BRE",
                    "Location": "A",
                    "FDR": 1350,
                    "FDR_A": 1350,
                    "FDR_D": 1350,
                },
                {
                    "Team": "ARS",
                    "Gameweek": "GW14",
                    "Opponent": "IPS",
                    "Location": "H",
                    "FDR": 1050,
                    "FDR_A": 1050,
                    "FDR_D": 1050,
                },
            ]
        )
        res = synthesize_omniscient_data(
            players_df, fixtures_df, [1.0, 0.0, 0.0, 0.0, 0.0], min_gw=14
        )
        self.assertAlmostEqual(float(res.iloc[0]["Effective_FDR_Horizon_5GW"]), 1050.0)
