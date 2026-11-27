"""Unit Tests for Page Object Model (POM) Pre-Check Engine."""

import unittest
from unittest.mock import MagicMock

from fpl_dominator.pom import (
    FFSSeasonTickerPage,
    FPLSSOPage,
    FPLTransfersPage,
    POMCheckResult,
    POMReport,
)


class TestPOMReport(unittest.TestCase):
    """Tests for POMReport aggregation and evaluation."""

    def test_report_valid_when_all_pass(self):
        report = POMReport(
            results=[
                POMCheckResult("FPL", "Canvas", "div", True, 1, True, "OK"),
                POMCheckResult("FPL", "Squad", "table", True, 1, True, "OK"),
            ]
        )
        self.assertTrue(report.is_valid)
        self.assertEqual(len(report.critical_failures), 0)
        self.assertEqual(len(report.warnings), 0)

    def test_report_valid_when_only_non_critical_fails(self):
        report = POMReport(
            results=[
                POMCheckResult("FPL", "Canvas", "div", True, 1, True, "OK"),
                POMCheckResult("FPL", "Toggle", "button", False, 0, False, "Warn"),
            ]
        )
        self.assertTrue(report.is_valid)
        self.assertEqual(len(report.critical_failures), 0)
        self.assertEqual(len(report.warnings), 1)

    def test_report_invalid_when_critical_locator_fails(self):
        report = POMReport(
            results=[
                POMCheckResult("FPL", "Canvas", "div", True, 1, True, "OK"),
                POMCheckResult(
                    "FPL", "Squad Table", "table", False, 0, True, "Missing"
                ),
            ]
        )
        self.assertFalse(report.is_valid)
        self.assertEqual(len(report.critical_failures), 1)
        self.assertEqual(report.critical_failures[0].target_name, "Squad Table")


class TestPageObjects(unittest.TestCase):
    """Tests for Page Object locator probing logic."""

    def test_fpl_sso_page_locators_exist(self):
        mock_page = MagicMock()
        mock_locator = MagicMock()
        mock_locator.count.return_value = 1
        mock_page.locator.return_value = mock_locator

        sso = FPLSSOPage(mock_page)
        results = sso.precheck()

        self.assertEqual(len(results), 3)
        self.assertTrue(all(r.found for r in results))
        self.assertTrue(all(r.critical for r in results))

    def test_fpl_transfers_page_probe(self):
        mock_page = MagicMock()
        mock_locator = MagicMock()
        mock_locator.count.return_value = 1
        mock_page.locator.return_value = mock_locator

        transfers = FPLTransfersPage(mock_page)
        results = transfers.precheck()

        self.assertGreaterEqual(len(results), 5)
        names = [r.target_name for r in results]
        self.assertIn("Transfers Canvas", names)
        self.assertIn("Squad Table", names)
        self.assertIn("Market Position Filter", names)
        self.assertIn("Market Player Table", names)

    def test_ffs_season_ticker_page_probe(self):
        mock_page = MagicMock()
        mock_locator = MagicMock()
        mock_locator.count.return_value = 20
        mock_page.locator.return_value = mock_locator

        ticker = FFSSeasonTickerPage(mock_page)
        results = ticker.precheck()

        self.assertEqual(len(results), 4)
        names = [r.target_name for r in results]
        self.assertIn("Ticker View Select", names)
        self.assertIn("Ticker Grid Container", names)
        self.assertIn("Ticker Team Rows", names)


if __name__ == "__main__":
    unittest.main()
