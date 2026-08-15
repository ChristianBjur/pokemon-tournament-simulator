"""Application configuration and project paths."""

from dataclasses import dataclass
from pathlib import Path

import yaml


@dataclass(frozen=True)
class LimitlessConfig:
    """Limitless deck-statistics filters."""

    format: str
    rotation: str
    set: str


@dataclass(frozen=True)
class SimulationConfig:
    """Tournament simulation settings."""

    players: int
    swiss_rounds: int
    top_cut: int
    simulations: int
    random_seed: int


@dataclass(frozen=True)
class AppConfig:
    """Complete application configuration."""

    limitless: LimitlessConfig
    simulation: SimulationConfig


@dataclass(frozen=True)
class ProjectPaths:
    """Paths derived from the configuration file location."""

    root: Path
    playrates: Path
    raw_matchups: Path
    decks: Path
    matchup_matrix: Path
    tie_matrix: Path
    simulation_results: Path

    @classmethod
    def from_config(cls, config_path: Path) -> "ProjectPaths":
        """Build paths relative to a configuration file.

        Args:
            config_path: Path to the YAML configuration file.

        Returns:
            Project paths rooted beside the configuration file.
        """
        root = config_path.resolve().parent
        data = root / "data"
        return cls(
            root=root,
            playrates=data / "raw" / "playrates.csv",
            raw_matchups=data / "raw" / "matchups",
            decks=data / "processed" / "decks.csv",
            matchup_matrix=data / "processed" / "matchup_matrix.csv",
            tie_matrix=data / "processed" / "tie_matrix.csv",
            simulation_results=data / "simulations" / "results.csv",
        )

    def create_directories(self) -> None:
        """Create all data output directories.

        Returns:
            None.
        """
        for directory in {
            self.playrates.parent,
            self.raw_matchups,
            self.decks.parent,
            self.simulation_results.parent,
        }:
            directory.mkdir(parents=True, exist_ok=True)


def load_config(path: Path) -> AppConfig:
    """Load and validate YAML configuration.

    Args:
        path: Path to the YAML configuration file.

    Returns:
        Parsed application configuration.
    """
    values = yaml.safe_load(path.read_text(encoding="utf-8"))
    limitless = values["limitless"]
    simulation = values["simulation"]
    config = AppConfig(
        limitless=LimitlessConfig(
            format=str(limitless["format"]),
            rotation=str(limitless["rotation"]),
            set=str(limitless["set"]),
        ),
        simulation=SimulationConfig(
            players=int(simulation["players"]),
            swiss_rounds=int(simulation["swiss_rounds"]),
            top_cut=int(simulation["top_cut"]),
            simulations=int(simulation["simulations"]),
            random_seed=int(simulation["random_seed"]),
        ),
    )
    size = config.simulation.top_cut
    if not 2 <= size <= config.simulation.players or size & (size - 1):
        raise ValueError("simulation.top_cut must be a power of two between 2 and players")
    if config.simulation.players < 2 or config.simulation.simulations < 1:
        raise ValueError("players must be at least 2 and simulations must be positive")
    return config
