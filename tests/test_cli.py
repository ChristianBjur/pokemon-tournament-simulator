"""End-to-end tests for local CLI stages."""

import csv
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from src.config import ProjectPaths
from src.main import main


class CliTests(unittest.TestCase):
    """Verify processing and simulation through the public command interface."""

    def test_process_then_simulate(self) -> None:
        """Create processed inputs and a result report from local raw CSVs."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config_path = root / "config.yaml"
            config_path.write_text(
                "limitless:\n"
                "  format: standard\n"
                "  rotation: 2026\n"
                "  set: PBL\n"
                "simulation:\n"
                "  players: 8\n"
                "  swiss_rounds: 3\n"
                "  top_cut: 4\n"
                "  simulations: 3\n"
                "  random_seed: 7\n",
                encoding="utf-8",
            )
            paths = ProjectPaths.from_config(config_path)
            paths.create_directories()
            paths.playrates.write_text(
                "deck_id,deck_name,players,meta_share,wins,losses,ties,win_rate\n"
                "deck-a,Deck A,8,1.0,4,4,0,0.5\n",
                encoding="utf-8",
            )
            (paths.raw_matchups / "deck-a.csv").write_text(
                "deck_id,opponent_id,matches,wins,losses,ties,win_rate\n"
                "deck-a,deck-a,8,4,4,0,0.5\n",
                encoding="utf-8",
            )

            with redirect_stdout(io.StringIO()):
                main(["--config", str(config_path), "process"])
                main(["--config", str(config_path), "simulate"])

            with paths.simulation_results.open(newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["deck_id"], "deck-a")
            self.assertEqual(float(rows[0]["tournament_win_rate"]), 1.0)


if __name__ == "__main__":
    unittest.main()
