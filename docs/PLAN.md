# Pokémon TCG Tournament Simulator

## Goal

Build a program that:

1. Downloads deck play-rate statistics from Play Limitless.
2. Downloads matchup statistics for every deck.
3. Stores the data locally as CSV files.
4. Simulates tournaments using play rates and matchup probabilities.
5. Reports expected tournament performance for each deck.

---

## Project Structure

```text
pokemon-simulator/
├── PLAN.md
├── config.yaml
├── data/
│   ├── raw/
│   │   ├── playrates.csv
│   │   └── matchups/
│   ├── processed/
│   │   ├── decks.csv
│   │   └── matchup_matrix.csv
│   └── simulations/
├── src/
│   ├── scraper/
│   ├── data/
│   ├── simulation/
│   └── main.py
└── tests/
```

---

## 1. Download Play Rates

Source:

```text
https://play.limitlesstcg.com/decks
```

Make these configurable:

```text
format
rotation
set
```

Example:

```text
standard / 2026 / PBL
```

Save:

```text
data/raw/playrates.csv
```

Fields:

```text
deck_id
deck_name
players
meta_share
wins
losses
ties
win_rate
```

Use the Limitless deck URL slug as `deck_id`.

---

## 2. Download Matchups

For every deck found in the play-rate data, download its matchup page.

Example:

```text
/decks/mega-excadrill-ex/matchups/
?format=standard
&rotation=2026
&set=PBL
```

Save one file per deck:

```text
data/raw/matchups/mega-excadrill-ex.csv
```

Fields:

```text
deck_id
opponent_id
matches
wins
losses
ties
win_rate
```

Always preserve matchup sample size.

---

## 3. Process Data

Convert raw data into clean simulator inputs.

### decks.csv

```text
deck_id
deck_name
meta_share
```

### matchup_matrix.csv

Each cell represents:

```text
P(row deck beats column deck)
```

Example:

```text
                 dragapult   gardevoir
dragapult           0.50       0.55
gardevoir           0.45       0.50
```

For missing matchup data:

1. Use the observed matchup if available.
2. Otherwise use the reverse matchup.
3. Otherwise default to `0.50`.

Later, add statistical smoothing for small sample sizes.

---

## 4. Generate Tournament Field

Generate players according to observed metagame share.

Example:

```text
Dragapult       10%
Gardevoir        8%
Excadrill        6%
...
```

For a 256-player event, randomly assign 256 decks using these probabilities.

Normalize deck shares to 100% before sampling.

---

## 5. Simulate Matches

For two decks:

```text
Dragapult vs Gardevoir
```

look up the matchup probability and randomly determine the result.

Initially:

```text
Win  = 3 points
Tie  = 1 point
Loss = 0 points
```

Support ties if matchup data contains them.

---

## 6. Simulate Tournament

Support configurable:

```text
players
Swiss rounds
Top Cut size
number of simulations
random seed
```

Swiss pairing should:

- pair players with similar records,
- avoid repeat opponents where possible.

Top Cut should use single elimination.

---

## 7. Simulation Output

Run many tournaments rather than relying on one result.

For each deck report:

```text
meta share
average match win rate
Top Cut rate
Top 8 rate
Finals rate
tournament win rate
conversion rate
```

Example conversion:

```text
Meta share: 5%
Top 8 share: 10%

Conversion index = 10% / 5% = 2.0
```

Values above `1.0` mean the deck performs better than its representation would suggest.

---

## 8. Configuration

Example `config.yaml`:

```yaml
limitless:
  format: standard
  rotation: 2026
  set: PBL

simulation:
  players: 256
  swiss_rounds: 9
  top_cut: 8
  simulations: 10000
  random_seed: 12345
```

---

## 9. Commands

Target CLI:

```bash
python -m src.main download
python -m src.main process
python -m src.main simulate
```

Or:

```bash
python -m src.main update
```

to download and process the latest dataset.

---

## 10. Development Milestones

### Milestone 1
Download play rates to CSV.

### Milestone 2
Download matchup data for every deck.

### Milestone 3
Build the processed matchup matrix.

### Milestone 4
Implement individual match simulation.

### Milestone 5
Implement Swiss tournaments and Top Cut.

### Milestone 6
Run thousands of tournaments and produce aggregate results.

### Milestone 7
Improve accuracy with:

- matchup sample-size smoothing,
- better Swiss pairing,
- accurate tiebreakers,
- historical metagame snapshots.

---

## Design Rules

- Keep scraping separate from simulation.
- Simulator must work entirely from local CSV files.
- Keep raw downloaded data unchanged.
- Use deck URL slugs as unique IDs.
- Store probabilities as decimals.
- Preserve matchup sample sizes.
- Make format, rotation, and set configurable.
- Support deterministic simulations with a random seed.
- Avoid creating lots of one line helper functions.
- Do not implement features not listed in this document