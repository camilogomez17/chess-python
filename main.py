"""Local chess training and replay analysis."""
import argparse
import time

import chess

from vision import calibrate, recognize, samples


def layout(board):
    return "".join(str(board.piece_at(i) or ".")
                   for i in chess.SQUARES_180)


def match_move(board, observed):
    for move in board.legal_moves:
        board.push(move)
        try:
            if layout(board) == observed:
                return move
        finally:
            board.pop()
    return None


def search(board, depth, alpha=-float("inf"), beta=float("inf")):
    """Negamax with alpha-beta pruning. Scores favor the side to move."""
    if board.is_checkmate():
        return -100000 - depth, None
    if board.is_game_over():
        return 0, None
    if depth == 0:
        values = (0, 100, 320, 330, 500, 900, 0)
        score = sum(values[p.piece_type] * (1 if p.color == board.turn else -1)
                    for p in board.piece_map().values())
        return score, None

    best, choice = -float("inf"), None
    for move in board.legal_moves:
        board.push(move)
        try:
            score = -search(board, depth - 1, -beta, -alpha)[0]
        finally:
            board.pop()
        if score > best:
            best, choice = score, move
        alpha = max(alpha, best)
        if alpha >= beta:
            break
    return best, choice


def report(board, depth):
    score, move = search(board, depth)
    print(board.fen())
    if move is None:
        print("Result", board.result())
    else:
        value = "forced win" if score > 90000 else "forced loss" if score < -90000 else f"{score:+} cp"
        print("White" if board.turn else "Black", board.san(move), value)


def find_board():
    from mss import mss
    from detect import locate

    print("Show the starting board on the primary display. Scanning in 3 seconds.", flush=True)
    time.sleep(3)
    with mss() as screen:
        monitor = screen.monitors[1]
        region = locate(screen.grab(monitor), monitor)
    if region:
        print("Detected board", region)
    else:
        print("Could not identify a single board. Opening manual selection.")
    return region


def watch(region, flipped, depth):
    from mss import mss

    board = chess.Board()
    with mss() as screen:
        def capture():
            return samples(screen.grab(region), flipped)

        print("Show the starting position. Calibrating in 3 seconds.", flush=True)
        time.sleep(3)
        templates = calibrate(capture(), layout(board))
        print("Ready. Play one move at a time.", flush=True)
        previous = None
        while not board.is_game_over():
            time.sleep(0.15)
            observed = recognize(templates, capture())
            if observed == layout(board):
                previous = None
                continue
            if previous != observed:
                previous = observed
                continue
            move = match_move(board, observed)
            if move is None:
                print("No legal match. Restore the last position or restart.")
                previous = None
                continue
            print("Played", board.san(move))
            board.push(move)
            report(board, depth)
            previous = None


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=False)
    mode.add_argument("--manual", action="store_true", help="Drag to select the board")
    mode.add_argument("--moves", nargs="*", help="SAN moves from the start")
    mode.add_argument("--screen", nargs=3, type=int, metavar=("LEFT", "TOP", "SIZE"))
    parser.add_argument("--flipped", action="store_true")
    parser.add_argument("--depth", type=int, choices=range(1, 5), default=2)
    args = parser.parse_args()
    if args.moves is None:
        if args.screen:
            left, top, size = args.screen
            if size < 128:
                parser.error("Board size must be at least 128 pixels")
            region = left, top, left + size, top + size
        else:
            region = None if args.manual else find_board()
        if region is None:
            from selection import select_board
            try:
                region = select_board()
            except ImportError:
                parser.error("Board selection needs Tkinter. Install Tk or use --screen LEFT TOP SIZE.")
            if region is None:
                raise SystemExit
            x, y, right, _ = region
            print(f"Reuse this crop with --screen {x} {y} {right - x}")
        try:
            watch(region, args.flipped, args.depth)
        except ValueError as error:
            parser.exit(1, f"{error}\n")
        except KeyboardInterrupt:
            pass
    else:
        game = chess.Board()
        for san in args.moves:
            game.push_san(san)
        report(game, args.depth)
