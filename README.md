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

The program scans the primary display in memory, waiting one second between unsuccessful scans. It never opens a selector or asks for coordinates. Show one unobstructed board. The detector looks for evenly spaced edges and alternating background brightness, including on wood themes. A "Board detected" message means it located the grid. For analysis, show the standard starting position so it can learn the pieces. Starting the monitor midgame does not reconstruct prior moves or castling rights. Disable move highlights and animations. When the terminal reports tracking, play one move at a time.

Only the detected area is sampled while tracking. Two matching observations are required before accepting a legal move. If the board stays unreadable for about two seconds, full-display scanning resumes. A new starting position resets the game automatically. A moved or resized midgame board may need to return to the starting position for detection. Low contrast, heavy borders and multiple boards can prevent detection.
