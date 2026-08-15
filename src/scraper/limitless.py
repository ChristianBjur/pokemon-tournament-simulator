"""Download and parse deck statistics from Play Limitless."""

import csv
import re
import time
from pathlib import Path
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup, Tag

from src.config import LimitlessConfig, ProjectPaths

BASE_URL = "https://play.limitlesstcg.com"
FIELDS_PLAYRATES = (
    "deck_id",
    "deck_name",
    "players",
    "meta_share",
    "wins",
    "losses",
    "ties",
    "win_rate",
)
FIELDS_MATCHUPS = (
    "deck_id",
    "opponent_id",
    "matches",
    "wins",
    "losses",
    "ties",
    "win_rate",
)


def _statistics_table(html: str, required_headers: set[str]) -> tuple[Tag, list[str]]:
    """Find a statistics table by its column headings.

    Args:
        html: Limitless HTML page.
        required_headers: Headings that identify the desired table.

    Returns:
        Matching table and its ordered headings.
    """
    soup = BeautifulSoup(html, "html.parser")
    for table in soup.find_all("table"):
        headers = [cell.get_text(" ", strip=True) for cell in table.find_all("th")]
        if required_headers <= set(headers):
            return table, headers
    raise ValueError(f"Limitless table with headings {sorted(required_headers)} was not found")


def _deck_slug(row: Tag) -> str:
    """Extract a Limitless deck slug from a table row.

    Args:
        row: Parsed HTML table row.

    Returns:
        Deck URL slug.
    """
    link = row.select_one('a[href^="/decks/"]')
    if link is None:
        raise ValueError("Limitless deck row has no deck link")
    parts = urlparse(str(link["href"])).path.strip("/").split("/")
    return parts[1]


def _score(value: str) -> tuple[int, int, int]:
    """Parse a wins-losses-ties score.

    Args:
        value: Score text from a Limitless table.

    Returns:
        Wins, losses, and ties.
    """
    match = re.search(r"(\d+)\s*-\s*(\d+)\s*-\s*(\d+)", value)
    if match is None:
        raise ValueError(f"Invalid Limitless score: {value}")
    return tuple(map(int, match.groups()))


def _decimal_percent(value: str) -> float:
    """Convert percentage text to a decimal probability.

    Args:
        value: Percentage such as ``52.30%``.

    Returns:
        Decimal probability.
    """
    return float(value.strip().removesuffix("%")) / 100


def parse_playrates(html: str) -> list[dict[str, object]]:
    """Parse the Limitless deck overview table.

    Args:
        html: Limitless deck overview HTML.

    Returns:
        Play-rate records ready for CSV output.
    """
    table, headers = _statistics_table(
        html, {"Deck", "Count", "Share", "Score", "Win %"}
    )
    columns = {name: headers.index(name) for name in {"Deck", "Count", "Share", "Score", "Win %"}}
    records = []
    for row in table.find_all("tr"):
        cells = row.find_all("td")
        if len(cells) < len(headers):
            continue
        wins, losses, ties = _score(cells[columns["Score"]].get_text(" ", strip=True))
        records.append(
            {
                "deck_id": _deck_slug(row),
                "deck_name": cells[columns["Deck"]].get_text(" ", strip=True),
                "players": int(cells[columns["Count"]].get_text(strip=True).replace(",", "")),
                "meta_share": _decimal_percent(cells[columns["Share"]].get_text(strip=True)),
                "wins": wins,
                "losses": losses,
                "ties": ties,
                "win_rate": _decimal_percent(cells[columns["Win %"]].get_text(strip=True)),
            }
        )
    return records


def parse_matchups(html: str, deck_id: str) -> list[dict[str, object]]:
    """Parse one Limitless matchup table.

    Args:
        html: Limitless matchup-page HTML.
        deck_id: Slug of the deck whose page was downloaded.

    Returns:
        Matchup records ready for CSV output.
    """
    table, headers = _statistics_table(html, {"Deck", "Matches", "Score", "Win %"})
    columns = {name: headers.index(name) for name in {"Deck", "Matches", "Score", "Win %"}}
    records = []
    for row in table.find_all("tr"):
        cells = row.find_all("td")
        if len(cells) < len(headers):
            continue
        wins, losses, ties = _score(cells[columns["Score"]].get_text(" ", strip=True))
        records.append(
            {
                "deck_id": deck_id,
                "opponent_id": _deck_slug(row),
                "matches": int(cells[columns["Matches"]].get_text(strip=True).replace(",", "")),
                "wins": wins,
                "losses": losses,
                "ties": ties,
                "win_rate": _decimal_percent(cells[columns["Win %"]].get_text(strip=True)),
            }
        )
    return records


def _write_csv(path: Path, fields: tuple[str, ...], records: list[dict[str, object]]) -> None:
    """Write records with a stable CSV schema.

    Args:
        path: Destination CSV path.
        fields: Ordered column names.
        records: Rows to write.

    Returns:
        None.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(records)


def download_all(config: LimitlessConfig, paths: ProjectPaths) -> tuple[int, int]:
    """Download play rates and all corresponding matchup pages.

    Args:
        config: Limitless filters to send as query parameters.
        paths: Raw CSV destinations.

    Returns:
        Numbers of decks and matchup records downloaded.
    """
    params = {"format": config.format, "rotation": config.rotation, "set": config.set}
    session = requests.Session()
    session.headers["User-Agent"] = "pokemon-tournament-simulator/0.1"
    response = session.get(f"{BASE_URL}/decks", params=params, timeout=30)
    response.raise_for_status()
    playrates = parse_playrates(response.text)
    _write_csv(paths.playrates, FIELDS_PLAYRATES, playrates)

    matchup_count = 0
    for deck in playrates:
        deck_id = str(deck["deck_id"])
        response = session.get(
            f"{BASE_URL}/decks/{deck_id}/matchups/", params=params, timeout=30
        )
        response.raise_for_status()
        matchups = parse_matchups(response.text, deck_id)
        _write_csv(paths.raw_matchups / f"{deck_id}.csv", FIELDS_MATCHUPS, matchups)
        matchup_count += len(matchups)
        time.sleep(0.1)
    return len(playrates), matchup_count
