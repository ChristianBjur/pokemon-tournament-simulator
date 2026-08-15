# Pokémon TCG Tournament Simulator

This program downloads Pokémon TCG metagame and matchup statistics from
[Play Limitless](https://play.limitlesstcg.com/decks), converts them into local
probability matrices, and estimates deck performance over repeated Swiss events
with a single-elimination Top Cut.

## Setup

Python 3.11 or newer is required. Install the project and its three runtime
dependencies with:

```bash
python3 -m pip install -e .
```

Edit `config.yaml` to select a Limitless format, rotation, set, tournament size,
round count, Top Cut size, simulation count, and random seed.

## Commands

Run the complete data refresh:

```bash
python3 -m src.main update
```

Or run each stage independently:

```bash
python3 -m src.main download
python3 -m src.main process
python3 -m src.main simulate
```

Use another configuration file with `--config path/to/config.yaml` before the
command. Downloads are written to `data/raw`, processed inputs to
`data/processed`, and the latest report to `data/simulations/results.csv`.

`matchup_matrix.csv` stores row-deck win probabilities. `tie_matrix.csv` stores
the corresponding tie probabilities. A simulated loss uses the remaining
probability. Missing matchups use the reverse observation when available and
otherwise default to a 50% win probability with no tie.

## Report fields

- `meta_share`: normalized source metagame share.
- `average_match_win_rate`: wins divided by all played matches; byes are excluded.
- `top_cut_rate`, `top_8_rate`, and `finals_rate`: qualification count divided by
  simulated entries of that deck.
- `tournament_win_rate`: share of simulated tournaments won by the deck.
- `conversion_rate`: the deck's share of Top 8 positions divided by its metagame
  share.

Swiss players are paired by points and do not repeat opponents when another
opponent is available. Standings ties are resolved by match wins and then the
seeded random generator. Top Cut ties advance one of the tied players at random.

## Tests

```bash
python3 -m unittest discover -s tests -v
```
