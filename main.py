"""Local chess training and replay analysis."""
import argparse
import time

import chess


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
    _, move = search(board, depth)
    if move is None:
        print("Game over", board.result(), flush=True)
    else:
        side = "White" if board.turn else "Black"
        print(f"{side} best move  {board.san(move)}", flush=True)


def positions(observed, turn=None):
    """Generate legal turn hypotheses without inventing special move rights."""
    if len(observed) != 64 or observed.count("K") != 1 or observed.count("k") != 1:
        return []
    board = chess.Board(None)
    for square, label in zip(chess.SQUARES_180, observed):
        if label != ".":
            board.set_piece_at(square, chess.Piece.from_symbol(label))
    options = []
    for side in (chess.WHITE, chess.BLACK):
        board.turn = side
        if (turn is None or turn == side) and board.is_valid():
            options.append(board.copy())
    return options


class Tracker:
    def __init__(self, depth, turn=None):
        self.depth = depth
        self.turn = turn
        self.starting = layout(chess.Board())
        self.board = None
        self.pending = []
        self.paused = False

    def accept(self, observed):
        if self.board is not None and observed == layout(self.board):
            if self.paused:
                report(self.board, self.depth)
                self.paused = False
            return True
        if observed == self.starting:
            self.board = chess.Board()
            self.pending = []
            print("Starting position recognized.", flush=True)
        elif self.board is not None:
            move = match_move(self.board, observed)
            if move is not None:
                print("Played", self.board.san(move))
                self.board.push(move)
            else:
                # Rewinding a replay preserves rights and the side to move.
                earlier = self.board.copy()
                while earlier.move_stack:
                    earlier.pop()
                    if layout(earlier) == observed:
                        self.board = earlier
                        break
                else:
                    if not positions(observed):
                        if not self.paused:
                            print("Recommendation paused. Waiting for a valid board.", flush=True)
                        self.paused = True
                        return False
                    if layout(self.board) != self.starting:
                        self.turn = None  # Initial turn is stale after a jump.
                    self.board = None
                    return self.accept(observed)
        elif self.pending:
            if observed == layout(self.pending[0]):
                return True
            for candidate in self.pending:
                move = match_move(candidate, observed)
                if move is not None:
                    candidate.push(move)
                    self.board = candidate
                    self.pending = []
                    break
            else:
                return False
        else:
            choices = positions(observed, self.turn)
            if not choices:
                return False
            print("Midgame estimate. Assuming no castling or en passant rights.", flush=True)
            if len(choices) > 1:
                self.pending = choices
                print("Waiting for one legal move to determine the turn.", flush=True)
                return True
            self.board = choices[0]
        self.paused = False
        report(self.board, self.depth)
        return True


def watch(flipped, depth, turn):
    try:
        from mss import MSS
    except ImportError:  # Older 10.x releases expose only the factory.
        from mss import mss as MSS
    from mss.exception import ScreenShotError
    from monitor import monitor_board

    tracker = Tracker(depth, turn)
    while True:
        try:
            with MSS() as screen:
                monitor_board(screen, tracker.starting, tracker.accept, flipped)
        except ScreenShotError as error:
            print(f"Capture unavailable. Check screen recording permission. {error}", flush=True)
            time.sleep(5)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--fen", help="Analyze an exact position without screen capture")
    mode.add_argument("--turn", choices=["white", "black"], help="Side to move on first midgame detection")
    mode.add_argument("--moves", nargs="*", help="SAN moves from the start")
    parser.add_argument("--flipped", action="store_true")
    parser.add_argument("--depth", type=int, choices=range(1, 5), default=2)
    args = parser.parse_args()
    if args.fen is not None:
        try:
            board = chess.Board(args.fen)
        except ValueError as error:
            parser.error(str(error))
        if not board.is_valid():
            parser.error("Invalid position")
        report(board, args.depth)
    elif args.moves is None:
        try:
            watch(args.flipped, args.depth, {"white": True, "black": False}.get(args.turn))
        except KeyboardInterrupt:
            pass
    else:
        game = chess.Board()
        for san in args.moves:
            game.push_san(san)
        report(game, args.depth)
