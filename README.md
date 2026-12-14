# Chess Python

A Python prototype for studying replays and practice games where engine assistance is allowed. It reads a selected screen region in memory without saving video.

## Quick start

Use Python 3.10 or newer. From this directory run

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest
python main.py --moves f3 e5 g4
```

Black should find Qh4#. The custom engine uses negamax, alpha-beta pruning and material values. Scores are in centipawns from the side to move. Equal scores keep the first legal candidate. Expect weak positional play at the default two-ply depth.

## Continuous screen mode

Allow screen recording for your terminal on macOS, then run `python main.py`. Use `python main.py --flipped` for Black at the bottom. Stop with Ctrl+C.

The program scans the primary display for one visible board and never opens a selector. Keep the board unobstructed and disable animations and move highlights. Use only for replays or practice where engine help is permitted.

## Join a replay in progress

1. Once per theme, show the standard starting position until the terminal reports recognition. This saves small square samples in `.piece-samples.json` beside the script, excluded from Git. A different theme replaces the saved one.
2. Open a later position using the same theme. Run `python main.py --turn white` or `python main.py --turn black` to get an immediate suggestion for the side to move. Use `--flipped` independently if Black is at the bottom.
3. With just `python main.py`, the tracker waits for one legal move if both turns are possible. It then recommends a reply and keeps tracking. Advance one move at a time. Restart for an unrelated game.

A visually plausible mistake can still be a legal position. Midgame capture assumes no castling or en passant rights and cannot recover draw history. For an exact position with turn and special rights, copy a full FEN from the replay and run

```sh
python main.py --fen 'rnbqkbnr/pppp1ppp/8/4p3/6P1/5P2/PPPPP2P/RNBQKBNR b KQkq g3 0 2'
```

The best move is the highest scoring legal move found at the requested depth. Try `--depth 3` for deeper search. Slow searches can miss rapid moves.

## Reading recommendations

The terminal prints a fresh suggestion for the side to move after each stable position change. Moves use standard algebraic notation, including captures (exd5), castling (O-O), check (+) and mate (#). Unchanged frames do not repeat the suggestion. Rewinding within tracked history restores the earlier position. After skipping ahead, the tracker may wait for a legal move to establish the turn.
