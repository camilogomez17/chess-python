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


def watch(flipped, depth):
    from mss import mss
    from mss.exception import ScreenShotError
    from monitor import monitor_board

    board = chess.Board()
    starting = layout(board)

    def accept(observed):
        if observed == layout(board):
            return True
        if observed == starting:
            board.reset()
            print("New game.", flush=True)
            return True
        move = match_move(board, observed)
        if move is None:
            return False
        print("Played", board.san(move))
        board.push(move)
        report(board, depth)
        return True

    while True:
        try:
            with mss() as screen:
                monitor_board(screen, starting, accept, flipped)
        except ScreenShotError as error:
            print(f"Capture unavailable. Check screen recording permission. {error}", flush=True)
            time.sleep(5)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--moves", nargs="*", help="SAN moves from the start")
    parser.add_argument("--flipped", action="store_true")
    parser.add_argument("--depth", type=int, choices=range(1, 5), default=2)
    args = parser.parse_args()
    if args.moves is None:
        try:
            watch(args.flipped, args.depth)
        except KeyboardInterrupt:
            pass
    else:
        game = chess.Board()
        for san in args.moves:
            game.push_san(san)
        report(game, args.depth)
