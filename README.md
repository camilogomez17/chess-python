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

## Screen mode

On macOS allow screen recording for your terminal in Privacy & Security. Open a flat, unobstructed board at the standard starting position. Disable highlights, animations and move hints. Keep the terminal outside the board.

Put the board on your primary display and run `python main.py`. After three seconds the program scans the primary display in memory for a single flat, two-color checkerboard. It estimates the square size from the empty middle ranks and converts capture pixels to screen coordinates. Keep the board still through calibration. Only the selected region is monitored afterward. Restart if you move or resize the board. Textured boards, grid lines or multiple boards may require manual selection.

If detection fails, the selector opens automatically. Use `python main.py --manual` to skip the full-display scan or correct a bad crop. Drag from the top left to the bottom right of the playing area. Align the cyan grid with all 64 squares and release. Press Escape to cancel. This picker requires Tkinter. Use `python main.py --flipped` if Black is at the bottom.

For repeat sessions or systems without Tkinter, use `python main.py --screen LEFT TOP SIZE` with your own coordinates.

Replace LEFT TOP SIZE with the left edge, top edge and side length of the 8×8 playing area in screen coordinates. Exclude labels outside the board. Add `--flipped` for Black at the bottom. Keep the board still during the three-second countdown.

Wait for Ready, play e4 and check that the terminal reports e4 before moving again. Press Ctrl+C to stop. Increase search with `--depth 3` at the cost of slower capture.

The recognizer compares sampled colors against starting squares and waits for two matching observations. Only a legal successor advances the internal board. This preserves castling and en passant history. Changed themes, overlays, fast playback or missed moves can interrupt tracking. Return to the last recognized position or restart from the beginning.
