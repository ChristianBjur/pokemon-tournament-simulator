"""Tests for match and tournament simulation."""

import random
import unittest

from src.config import SimulationConfig
from src.simulation.engine import (
    Deck,
    Player,
    pair_swiss,
    play_match,
    run_tournament,
    simulate_many,
)


class SimulationTests(unittest.TestCase):
    """Verify deterministic matches, pairing, and aggregate results."""

    def setUp(self) -> None:
        """Create a neutral two-deck metagame."""
        self.decks = [Deck("a", "Deck A", 0.6), Deck("b", "Deck B", 0.4)]
        self.wins = {(row, column): 0.5 for row in ("a", "b") for column in ("a", "b")}
        self.ties = {(row, column): 0.0 for row in ("a", "b") for column in ("a", "b")}
        self.config = SimulationConfig(8, 3, 4, 30, 12345)

    def test_tie_awards_one_point(self) -> None:
        """Record a forced tie and award one Swiss point to each player."""
        first, second = Player(0, "a"), Player(1, "b")
        ties = self.ties | {("a", "b"): 1.0}
        wins = self.wins | {("a", "b"): 0.0}

        outcome = play_match(first, second, wins, ties, random.Random(1))

        self.assertEqual(outcome, 0)
        self.assertEqual((first.points, second.points), (1, 1))
        self.assertEqual((first.ties, second.ties), (1, 1))

    def test_pairing_avoids_repeat_opponent(self) -> None:
        """Avoid a previous pairing when unused opponents remain."""
        players = [Player(index, "a") for index in range(4)]
        players[0].opponents.add(1)
        players[1].opponents.add(0)

        pairs, bye = pair_swiss(players, random.Random(2))

        self.assertIsNone(bye)
        self.assertNotIn({0, 1}, [{first.player_id, second.player_id} for first, second in pairs])

    def test_tournament_advancement_sizes(self) -> None:
        """Populate the configured Top Cut, Top 8, and finals milestones."""
        result = run_tournament(
            self.decks, self.config, self.wins, self.ties, random.Random(3)
        )

        self.assertEqual(len(result.players), 8)
        self.assertEqual(len(result.top_cut), 4)
        self.assertEqual(len(result.top_8), 4)
        self.assertEqual(len(result.finalists), 2)
        self.assertIn(result.champion, result.finalists)

    def test_aggregate_simulation_is_deterministic(self) -> None:
        """Return identical aggregate output for the same random seed."""
        first = simulate_many(self.decks, self.config, self.wins, self.ties)
        second = simulate_many(self.decks, self.config, self.wins, self.ties)

        self.assertEqual(first, second)
        self.assertAlmostEqual(sum(float(row["tournament_win_rate"]) for row in first), 1.0)


if __name__ == "__main__":
    unittest.main()
