"""Command-line interface for the tournament simulator."""

import argparse
from pathlib import Path

from src.config import ProjectPaths, load_config
from src.data import process_data
from src.scraper import download_all
from src.simulation import load_inputs, simulate_many, write_results


def build_parser() -> argparse.ArgumentParser:
    """Create the command-line argument parser.

    Returns:
        Configured argument parser.
    """
    parser = argparse.ArgumentParser(description="Pokemon TCG tournament simulator")
    parser.add_argument(
        "--config", type=Path, default=Path("config.yaml"), help="YAML configuration path"
    )
    parser.add_argument(
        "command", choices=("download", "process", "simulate", "update")
    )
    return parser


def main(argv: list[str] | None = None) -> None:
    """Run a requested data or simulation command.

    Args:
        argv: Optional command-line arguments, excluding the executable name.

    Returns:
        None.
    """
    arguments = build_parser().parse_args(argv)
    config_path = arguments.config.resolve()
    config = load_config(config_path)
    paths = ProjectPaths.from_config(config_path)
    paths.create_directories()

    if arguments.command in {"download", "update"}:
        deck_count, matchup_count = download_all(config.limitless, paths)
        print(f"Downloaded {deck_count} decks and {matchup_count} matchup rows")
    if arguments.command in {"process", "update"}:
        deck_count, matchup_count = process_data(paths)
        print(f"Processed {deck_count} decks and {matchup_count} observed matchups")
    if arguments.command == "simulate":
        decks, win_probabilities, tie_probabilities = load_inputs(paths)
        rows = simulate_many(
            decks, config.simulation, win_probabilities, tie_probabilities
        )
        write_results(paths.simulation_results, rows)
        print(
            f"Simulated {config.simulation.simulations} tournaments; "
            f"wrote {paths.simulation_results}"
        )


if __name__ == "__main__":
    main()
