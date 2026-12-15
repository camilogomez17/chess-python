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

Black should find Qh4#. The custom engine uses negamax and alpha-beta pruning. It scores material, central pawns, minor-piece development and king placement. At the depth limit it can search captures, promotions and check evasions for up to four more plies. This is a shallow heuristic search and can still miss tactics.

## Continuous screen mode

Allow screen recording for your terminal on macOS, then run `python main.py`. At detection, the program estimates orientation from contrasting light and dark pieces near each end. Sparse or unusual themes may default to White below. Override with `--flipped` (Black below) or `--white-bottom`. Stop with Ctrl+C.

The program scans the primary display for one visible board and never opens a selector. Keep the board unobstructed and disable animations. Leave last-move highlights enabled for turn detection. Use only for replays or practice where engine help is permitted.

## Join a replay in progress

1. Once per theme, show the standard starting position until the terminal reports recognition. This saves small square samples in `.piece-samples.json` beside the script, excluded from Git. A different theme replaces the saved one.
2. Open a later position using the same theme. Screen mode defaults to `--turn bottom`. When either side could legally move, it immediately recommends a move for the bottom player. If the other color moves first, the tracker can correct itself. The standard starting position still begins with White. Run `python main.py --turn white` or `python main.py --turn black` to get an immediate suggestion for the side to move. Use `--flipped` independently if Black is at the bottom.
3. When joining early, the tracker searches for a short legal opening matching the visible pieces, up to three moves per side. This bounded search can miss some move orders, especially after captures. Repeated positions later in the game can look identical. An explicit `--turn` takes precedence. With `--turn auto`, if both turns are possible, the tracker looks for two stable highlighted squares with a plausible source and destination. It estimates the next turn from the piece on the destination. If the evidence is inconclusive, it waits for one legal move. It then recommends a reply and keeps tracking. Advance one move at a time. Restart for an unrelated game.

A visually plausible mistake can still be a legal position. When joining midgame, kings and rooks on their original squares receive castling rights. En passant is enabled if exactly one plausible double pawn push permits a legal capture. Screenshots cannot confirm these rights or draw history. For an exact position with turn and special rights, copy a full FEN from the replay and run

```sh
python main.py --fen 'rnbqkbnr/pppp1ppp/8/4p3/6P1/5P2/PPPPP2P/RNBQKBNR b KQkq g3 0 2'
```

The best move is the highest scoring legal move found at the requested depth. Try `--depth 3` for deeper search. Screen mode runs one background search at a time. A changed observation cancels the previous search. Uncertain squares pause recommendations until the image stabilizes. If this persists, remove highlights and show the starting board again to recalibrate. Fast playback can skip positions. If the tracker misses several moves while determining the turn, it uses the newest valid position and waits for a legal transition.

## Reading recommendations

On macOS, screen mode highlights the recommended move for the side to move after each stable position change. A solid green outline marks the piece and a dashed green outline marks its destination. For castling, move the king to the marked square. The destination shows the move in standard algebraic notation, including promotion and check, in black on a centered white label covering 20% of the square. The click-through overlay clears on board changes, loss of tracking or exit.

The display helper uses AppKit through the Swift toolchain included in Xcode Command Line Tools. First launch can take a moment. Install the tools with `xcode-select --install` if needed. No new Python dependencies are required.

Use `python main.py --text` for terminal recommendations. Other platforms, `--moves` and `--fen` use text automatically. Moves use standard algebraic notation, including captures (exd5), castling (O-O), check (+) and mate (#). Unchanged frames do not repeat the suggestion. Rewinding within tracked history restores the earlier position. After skipping ahead, the tracker may wait for a legal move to establish the turn.

When one or two squares remain unclear after visual retries, the tracker compares the visible squares with the last confirmed position and every legal next move. Only a unique match can advance tracking. Ambiguous frames still pause analysis.
