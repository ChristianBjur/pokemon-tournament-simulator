"""Convert raw Limitless CSV files into simulator inputs."""

import csv
from pathlib import Path

from src.config import ProjectPaths


def _read_csv(path: Path) -> list[dict[str, str]]:
    """Read a CSV file into dictionaries.

    Args:
        path: CSV file to read.

    Returns:
        CSV rows keyed by column name.
    """
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _write_matrix(path: Path, deck_ids: list[str], values: list[list[float]]) -> None:
    """Write a square probability matrix.

    Args:
        path: Matrix CSV destination.
        deck_ids: Row and column deck identifiers.
        values: Probability values ordered like ``deck_ids``.

    Returns:
        None.
    """
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["deck_id", *deck_ids])
        for deck_id, row in zip(deck_ids, values, strict=True):
            writer.writerow([deck_id, *(f"{value:.6f}" for value in row)])


def process_data(paths: ProjectPaths) -> tuple[int, int]:
    """Build deck, win-probability, and tie-probability CSV files.

    Direct observations take priority, followed by reversed observations and
    finally a 50/50 matchup with no tie probability.

    Args:
        paths: Raw input and processed output paths.

    Returns:
        Numbers of decks and observed matchup pairs processed.
    """
    playrates = _read_csv(paths.playrates)
    decks_by_id: dict[str, dict[str, object]] = {}
    for row in playrates:
        deck_id = row["deck_id"]
        deck = decks_by_id.setdefault(
            deck_id,
            {"deck_id": deck_id, "deck_name": row["deck_name"], "meta_share": 0.0},
        )
        deck["meta_share"] = float(deck["meta_share"]) + float(row["meta_share"])

    decks = list(decks_by_id.values())
    deck_ids = list(decks_by_id)
    paths.decks.parent.mkdir(parents=True, exist_ok=True)
    with paths.decks.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=("deck_id", "deck_name", "meta_share"))
        writer.writeheader()
        writer.writerows(decks)

    observed: dict[tuple[str, str], list[int]] = {}
    for deck_id in deck_ids:
        matchup_path = paths.raw_matchups / f"{deck_id}.csv"
        if not matchup_path.exists():
            continue
        for row in _read_csv(matchup_path):
            key = (deck_id, row["opponent_id"])
            totals = observed.setdefault(key, [0, 0, 0, 0])
            for index, column in enumerate(("matches", "wins", "losses", "ties")):
                totals[index] += int(row[column])

    win_matrix: list[list[float]] = []
    tie_matrix: list[list[float]] = []
    for row_id in deck_ids:
        win_row, tie_row = [], []
        for column_id in deck_ids:
            direct = observed.get((row_id, column_id))
            reverse = observed.get((column_id, row_id))
            if direct:
                matches, wins, _, ties = direct
            elif reverse:
                matches, _, wins, ties = reverse
            else:
                matches, wins, ties = 1, 0.5, 0
            win_row.append(float(wins) / matches if direct or reverse else 0.5)
            tie_row.append(ties / matches)
        win_matrix.append(win_row)
        tie_matrix.append(tie_row)

    _write_matrix(paths.matchup_matrix, deck_ids, win_matrix)
    _write_matrix(paths.tie_matrix, deck_ids, tie_matrix)
    return len(decks), len(observed)
