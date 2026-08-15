"""Tests for processing raw matchup data."""

import csv
import tempfile
import unittest
from pathlib import Path

from src.config import ProjectPaths
from src.data.processor import process_data


class ProcessorTests(unittest.TestCase):
    """Verify processed deck and probability matrices."""

    def setUp(self) -> None:
        """Create an isolated raw-data tree for each test."""
        self.temporary_directory = tempfile.TemporaryDirectory()
        root = Path(self.temporary_directory.name)
        self.paths = ProjectPaths.from_config(root / "config.yaml")
        self.paths.create_directories()
        self.paths.playrates.write_text(
            "deck_id,deck_name,players,meta_share,wins,losses,ties,win_rate\n"
            "deck-a,Deck A,6,0.6,6,4,0,0.6\n"
            "deck-b,Deck B,4,0.4,4,6,0,0.4\n",
            encoding="utf-8",
        )
        (self.paths.raw_matchups / "deck-a.csv").write_text(
            "deck_id,opponent_id,matches,wins,losses,ties,win_rate\n"
            "deck-a,deck-b,10,6,3,1,0.6\n",
            encoding="utf-8",
        )

    def tearDown(self) -> None:
        """Remove the isolated data tree.

        Returns:
            None.
        """
        self.temporary_directory.cleanup()

    def test_direct_reverse_and_default_probabilities(self) -> None:
        """Prefer direct data, reverse missing data, and default the rest."""
        deck_count, matchup_count = process_data(self.paths)

        self.assertEqual((deck_count, matchup_count), (2, 1))
        with self.paths.matchup_matrix.open(newline="", encoding="utf-8") as handle:
            wins = {row["deck_id"]: row for row in csv.DictReader(handle)}
        with self.paths.tie_matrix.open(newline="", encoding="utf-8") as handle:
            ties = {row["deck_id"]: row for row in csv.DictReader(handle)}

        self.assertEqual(float(wins["deck-a"]["deck-a"]), 0.5)
        self.assertEqual(float(wins["deck-a"]["deck-b"]), 0.6)
        self.assertEqual(float(wins["deck-b"]["deck-a"]), 0.3)
        self.assertEqual(float(ties["deck-b"]["deck-a"]), 0.1)


if __name__ == "__main__":
    unittest.main()
