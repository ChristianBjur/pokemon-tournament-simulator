"""Tests for Limitless HTML parsing."""

import unittest
from pathlib import Path

from src.scraper.limitless import parse_matchups, parse_playrates

FIXTURES = Path(__file__).parent / "fixtures"


class ScraperParserTests(unittest.TestCase):
    """Verify conversion of Limitless tables into raw records."""

    def test_parse_playrates(self) -> None:
        """Parse deck identifiers, counts, scores, and decimal percentages."""
        html = (FIXTURES / "playrates.html").read_text(encoding="utf-8")
        rows = parse_playrates(html)

        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["deck_id"], "mega-excadrill-ex")
        self.assertEqual(rows[0]["players"], 1831)
        self.assertEqual(rows[0]["ties"], 70)
        self.assertAlmostEqual(float(rows[0]["meta_share"]), 0.0774)

    def test_parse_matchups(self) -> None:
        """Parse matchup opponents and preserve the complete sample size."""
        html = (FIXTURES / "matchups.html").read_text(encoding="utf-8")
        rows = parse_matchups(html, "mega-excadrill-ex")

        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1]["opponent_id"], "festival-lead")
        self.assertEqual(rows[1]["matches"], 637)
        self.assertEqual(
            rows[1]["wins"] + rows[1]["losses"] + rows[1]["ties"], 637
        )


if __name__ == "__main__":
    unittest.main()
