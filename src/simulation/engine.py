"""Match, Swiss, Top Cut, and aggregate tournament simulation."""

import csv
import random
from dataclasses import dataclass, field
from pathlib import Path

from src.config import ProjectPaths, SimulationConfig

RESULT_FIELDS = (
    "deck_id",
    "deck_name",
    "meta_share",
    "average_match_win_rate",
    "top_cut_rate",
    "top_8_rate",
    "finals_rate",
    "tournament_win_rate",
    "conversion_rate",
)


@dataclass(frozen=True)
class Deck:
    """A deck archetype and its metagame weight."""

    deck_id: str
    deck_name: str
    meta_share: float


@dataclass
class Player:
    """Mutable state for one simulated tournament entrant."""

    player_id: int
    deck_id: str
    points: int = 0
    wins: int = 0
    losses: int = 0
    ties: int = 0
    opponents: set[int] = field(default_factory=set)
    received_bye: bool = False


@dataclass(frozen=True)
class TournamentResult:
    """Player results and advancement milestones for one tournament."""

    players: list[Player]
    top_cut: set[int]
    top_8: set[int]
    finalists: set[int]
    champion: int


def _load_matrix(path: Path) -> dict[tuple[str, str], float]:
    """Load a square deck probability matrix.

    Args:
        path: Processed matrix CSV path.

    Returns:
        Probabilities keyed by row and column deck identifiers.
    """
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        columns = [name for name in reader.fieldnames or [] if name != "deck_id"]
        return {
            (row["deck_id"], column): float(row[column])
            for row in reader
            for column in columns
        }


def load_inputs(
    paths: ProjectPaths,
) -> tuple[list[Deck], dict[tuple[str, str], float], dict[tuple[str, str], float]]:
    """Load all processed simulator inputs.

    Args:
        paths: Processed CSV locations.

    Returns:
        Decks, win probabilities, and tie probabilities.
    """
    with paths.decks.open(newline="", encoding="utf-8") as handle:
        decks = [
            Deck(row["deck_id"], row["deck_name"], float(row["meta_share"]))
            for row in csv.DictReader(handle)
        ]
    return decks, _load_matrix(paths.matchup_matrix), _load_matrix(paths.tie_matrix)


def generate_field(decks: list[Deck], player_count: int, rng: random.Random) -> list[Player]:
    """Sample a tournament field from normalized metagame shares.

    Args:
        decks: Available deck archetypes.
        player_count: Number of tournament entrants.
        rng: Seeded random number generator.

    Returns:
        Newly initialized players.
    """
    choices = rng.choices(decks, weights=[deck.meta_share for deck in decks], k=player_count)
    return [Player(index, deck.deck_id) for index, deck in enumerate(choices)]


def play_match(
    first: Player,
    second: Player,
    win_probabilities: dict[tuple[str, str], float],
    tie_probabilities: dict[tuple[str, str], float],
    rng: random.Random,
    award_points: bool = True,
) -> int:
    """Simulate and record one match.

    Args:
        first: First player in the pairing.
        second: Second player in the pairing.
        win_probabilities: Chance that the row deck beats the column deck.
        tie_probabilities: Chance that the matchup ends in a tie.
        rng: Seeded random number generator.
        award_points: Whether to award Swiss standings points.

    Returns:
        ``1`` for a first-player win, ``-1`` for a second-player win, or ``0``
        for a tie.
    """
    key = (first.deck_id, second.deck_id)
    roll = rng.random()
    outcome = 1 if roll < win_probabilities[key] else 0 if roll < win_probabilities[key] + tie_probabilities[key] else -1
    first.opponents.add(second.player_id)
    second.opponents.add(first.player_id)
    if outcome == 1:
        first.wins += 1
        second.losses += 1
        first.points += 3 if award_points else 0
    elif outcome == -1:
        second.wins += 1
        first.losses += 1
        second.points += 3 if award_points else 0
    else:
        first.ties += 1
        second.ties += 1
        if award_points:
            first.points += 1
            second.points += 1
    return outcome


def pair_swiss(
    players: list[Player], rng: random.Random
) -> tuple[list[tuple[Player, Player]], Player | None]:
    """Pair one Swiss round by points while avoiding repeat opponents.

    Args:
        players: Current tournament entrants.
        rng: Seeded random number generator.

    Returns:
        Player pairs and an optional player receiving a bye.
    """
    pool = players.copy()
    rng.shuffle(pool)
    pool.sort(key=lambda player: player.points, reverse=True)
    bye = None
    if len(pool) % 2:
        bye_index = next(
            (index for index in range(len(pool) - 1, -1, -1) if not pool[index].received_bye),
            len(pool) - 1,
        )
        bye = pool.pop(bye_index)

    pairs = []
    while pool:
        first = pool.pop(0)
        opponent_index = min(
            range(len(pool)),
            key=lambda index: (
                pool[index].player_id in first.opponents,
                abs(first.points - pool[index].points),
                index,
            ),
        )
        pairs.append((first, pool.pop(opponent_index)))
    return pairs, bye


def _seed_order(size: int) -> list[int]:
    """Create a standard seeded single-elimination bracket order.

    Args:
        size: Power-of-two bracket size.

    Returns:
        Zero-based seed indexes in adjacent matchup order.
    """
    order, bracket_size = [1, 2], 2
    while bracket_size < size:
        bracket_size *= 2
        order = [seed for value in order for seed in (value, bracket_size + 1 - value)]
    return [seed - 1 for seed in order]


def run_tournament(
    decks: list[Deck],
    config: SimulationConfig,
    win_probabilities: dict[tuple[str, str], float],
    tie_probabilities: dict[tuple[str, str], float],
    rng: random.Random,
) -> TournamentResult:
    """Simulate one Swiss tournament followed by single elimination.

    Args:
        decks: Available deck archetypes and metagame weights.
        config: Tournament size and structure.
        win_probabilities: Match win probability matrix.
        tie_probabilities: Match tie probability matrix.
        rng: Seeded random number generator.

    Returns:
        Completed tournament result.
    """
    players = generate_field(decks, config.players, rng)
    for _ in range(config.swiss_rounds):
        pairs, bye = pair_swiss(players, rng)
        if bye:
            bye.points += 3
            bye.received_bye = True
        for first, second in pairs:
            play_match(first, second, win_probabilities, tie_probabilities, rng)

    standings = players.copy()
    rng.shuffle(standings)
    standings.sort(key=lambda player: (player.points, player.wins), reverse=True)
    seeds = standings[: config.top_cut]
    top_cut = {player.player_id for player in seeds}
    round_players = [seeds[index] for index in _seed_order(config.top_cut)]
    top_8 = {player.player_id for player in round_players} if len(round_players) <= 8 else set()
    finalists: set[int] = set()

    while len(round_players) > 1:
        if len(round_players) == 2:
            finalists = {player.player_id for player in round_players}
        winners = []
        for index in range(0, len(round_players), 2):
            first, second = round_players[index : index + 2]
            outcome = play_match(
                first, second, win_probabilities, tie_probabilities, rng, award_points=False
            )
            winners.append(first if outcome == 1 else second if outcome == -1 else rng.choice((first, second)))
        round_players = winners
        if len(round_players) == 8:
            top_8 = {player.player_id for player in round_players}

    return TournamentResult(players, top_cut, top_8, finalists, round_players[0].player_id)


def simulate_many(
    decks: list[Deck],
    config: SimulationConfig,
    win_probabilities: dict[tuple[str, str], float],
    tie_probabilities: dict[tuple[str, str], float],
) -> list[dict[str, object]]:
    """Run tournaments and aggregate deck performance.

    Args:
        decks: Available deck archetypes and metagame weights.
        config: Tournament and repetition settings.
        win_probabilities: Match win probability matrix.
        tie_probabilities: Match tie probability matrix.

    Returns:
        One aggregate report row per deck.
    """
    rng = random.Random(config.random_seed)
    totals = {
        deck.deck_id: {
            "entries": 0,
            "wins": 0,
            "matches": 0,
            "top_cut": 0,
            "top_8": 0,
            "finals": 0,
            "champions": 0,
        }
        for deck in decks
    }
    top_8_slots = 0
    for _ in range(config.simulations):
        result = run_tournament(decks, config, win_probabilities, tie_probabilities, rng)
        top_8_slots += len(result.top_8)
        for player in result.players:
            stats = totals[player.deck_id]
            stats["entries"] += 1
            stats["wins"] += player.wins
            stats["matches"] += player.wins + player.losses + player.ties
            stats["top_cut"] += player.player_id in result.top_cut
            stats["top_8"] += player.player_id in result.top_8
            stats["finals"] += player.player_id in result.finalists
            stats["champions"] += player.player_id == result.champion

    share_total = sum(deck.meta_share for deck in decks)
    rows = []
    for deck in decks:
        stats = totals[deck.deck_id]
        entries = int(stats["entries"])
        matches = int(stats["matches"])
        meta_share = deck.meta_share / share_total
        top_8_share = float(stats["top_8"]) / top_8_slots
        rows.append(
            {
                "deck_id": deck.deck_id,
                "deck_name": deck.deck_name,
                "meta_share": meta_share,
                "average_match_win_rate": float(stats["wins"]) / matches if matches else 0.0,
                "top_cut_rate": float(stats["top_cut"]) / entries if entries else 0.0,
                "top_8_rate": float(stats["top_8"]) / entries if entries else 0.0,
                "finals_rate": float(stats["finals"]) / entries if entries else 0.0,
                "tournament_win_rate": float(stats["champions"]) / config.simulations,
                "conversion_rate": top_8_share / meta_share if meta_share else 0.0,
            }
        )
    return rows


def write_results(path: Path, rows: list[dict[str, object]]) -> None:
    """Write aggregate simulation results to CSV.

    Args:
        path: Simulation report destination.
        rows: Aggregate rows returned by ``simulate_many``.

    Returns:
        None.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=RESULT_FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    key: f"{value:.6f}" if isinstance(value, float) else value
                    for key, value in row.items()
                }
            )
