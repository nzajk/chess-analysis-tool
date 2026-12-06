# chess-analysis

Analyze your Chess.com games and turn your recurring mistakes into puzzles.

Pipeline (✅ = implemented):

1. ✅ Fetch the last N games by username
2. Stockfish analysis of your moves only (with a FEN cache)
3. Store results with tags in SQLite
4. Aggregate, then rank patterns by rate and impact
5. LLM writes the coaching report from those verified stats
6. Build the puzzle set (own blunders and matching Lichess puzzles)
7. Solve and repeat, tracking which ones you miss

## Setup

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp config.example.json config.json   # then edit; config.json is gitignored
```

The API key can live in `config.json` (`llm.api_key`) or in the
`CHESS_ANALYSIS_LLM_API_KEY` environment variable, which wins if both are set.
Chess.com asks API clients to send contact info in the User-Agent, so set
`chesscom.user_agent` accordingly.

## Usage

```bash
chess-analysis fetch                         # username + filters from config.json
chess-analysis fetch hikaru -n 20 -t blitz -t rapid --rated-only
chess-analysis fetch -n 100 -o data/games.pgn  # or .json
```

## Layout

```
src/chess_analysis/
  config.py            JSON config + env overrides
  models.py            Game / Player / Color / Outcome
  chesscom/            API client, payload parser, errors
  services/            pipeline steps (game_fetcher.py = step 1)
  export.py            write games to PGN / JSON
  cli.py               argparse entry point
tests/                 pytest suite (no network)
```
