"""Local chess training and replay analysis."""

import argparse
import logging
import time
from concurrent.futures import CancelledError, ThreadPoolExecutor
from threading import Event, Lock

import chess

from cues import turn_after_highlight
from overlay import overlay

logger = logging.getLogger(__name__)


def layout(board):
    return "".join(str(board.piece_at(i) or ".") for i in chess.SQUARES_180)


def match_move(board, observed):
    for move in board.legal_moves:
        board.push(move)
        try:
            if layout(board) == observed:
                return move
        finally:
            board.pop()
    return None


def evaluate(board):
    """Centipawns from the perspective of the side to move."""
    values = (0, 100, 320, 330, 500, 900, 0)
    total = 0
    for square, piece in board.piece_map().items():
        file = chess.square_file(square)
        rank = chess.square_rank(square if piece.color else chess.square_mirror(square))
        center = min(file, 7 - file) + min(rank, 7 - rank)
        value = values[piece.piece_type]
        if piece.piece_type in (chess.KNIGHT, chess.BISHOP):
            value += 5 * center + (12 if rank > 0 else 0)
        elif piece.piece_type == chess.PAWN:
            value += 4 * rank + (20 if file in (3, 4) and rank >= 3 else 0)
        elif piece.piece_type == chess.KING and rank == 0 and file in (2, 6):
            value += 25
        total += value if piece.color == board.turn else -value
    return total


def search(board, depth, alpha=-float("inf"), beta=float("inf"), stop=None):
    """Negamax with alpha-beta pruning. Scores favor the side to move."""
    if stop is not None and stop.is_set():
        raise CancelledError
    if board.is_checkmate():
        return -100000 - depth, None
    if board.is_game_over():
        return 0, None
    best, choice = -float("inf"), None
    moves = board.legal_moves
    if depth <= 0:
        # Extend captures, promotions and forced check evasions by up to four plies.
        if depth <= -4:
            return evaluate(board), None
        if not board.is_check():
            best = evaluate(board)
            if best >= beta:
                return best, None
            alpha = max(alpha, best)
            moves = [m for m in moves if m.promotion or board.is_capture(m)]
    for move in sorted(moves, key=board.is_capture, reverse=True):
        board.push(move)
        try:
            score = -search(board, depth - 1, -beta, -alpha, stop)[0]
        finally:
            board.pop()
        if score > best:
            best, choice = score, move
        alpha = max(alpha, best)
        if alpha >= beta:
            break
    return best, choice


def recommendation(board, depth, stop=None):
    _, move = search(board, depth, stop=stop)
    if move is None:
        return f"Game over {board.result()}"
    side = "White" if board.turn else "Black"
    return f"{side} best move  {board.san(move)}"


def report(board, depth):
    print(recommendation(board, depth), flush=True)


class Analysis:
    """Only publish a result while its observed position is current."""

    def __init__(self, pool, markers=None):
        self.markers = markers
        self.covered = None
        self.pool = pool
        self.lock = Lock()
        self.stop = Event()

    def update_orientation(self, flipped):
        with self.lock:
            if self.markers:
                self.markers.flipped = flipped

    def update_region(self, region):
        with self.lock:
            if self.markers:
                self.markers.region = region

    def filter_label(self, observed):
        """Ignore the covered cell only while every other square is unchanged."""
        with self.lock:
            if self.covered is None:
                return observed
            index, confirmed = self.covered
            if (
                observed[:index] == confirmed[:index]
                and observed[index + 1 :] == confirmed[index + 1 :]
            ):
                return confirmed
            return observed

    def draw(self, move, san=""):
        try:
            self.markers.show(move, san)
        except BrokenPipeError:
            self.covered = None
            self.markers = None
            print("Overlay unavailable. Using text mode.", flush=True)

    def cancel(self):
        with self.lock:
            self.stop.set()
            if self.markers:
                self.covered = None
                self.draw(None)

    def submit(self, board, depth):
        with self.lock:
            self.stop.set()
            self.stop = Event()
            return self.pool.submit(self.run, board.copy(), depth, self.stop)

    def run(self, board, depth, stop):
        try:
            if self.markers:
                _, move = search(board, depth, stop=stop)
                message = board.san(move) if move else f"Game over {board.result()}"
            else:
                move = None
                message = recommendation(board, depth, stop)
        except CancelledError:
            return
        except Exception:
            logger.exception("Analysis failed")
            return
        with self.lock:
            if not stop.is_set():
                if self.markers:
                    self.covered = (
                        (chess.square_mirror(move.to_square), layout(board))
                        if move
                        else None
                    )
                    self.draw(move, message)
                if not self.markers or move is None:
                    print(message, flush=True)


def recover_pair(board, observed):
    """Recover a skipped intermediate frame only for a unique two-ply line."""
    found = None
    for first in board.legal_moves:
        board.push(first)
        try:
            reply = match_move(board, observed)
            if reply is not None:
                if found is not None:
                    return None
                found = first, reply
        finally:
            board.pop()
    return found


def infer_ep(board):
    """Return the only plausible target that allows a legal en passant capture."""
    step = 8 if board.turn == chess.WHITE else -8
    rank = 5 if board.turn == chess.WHITE else 2
    targets = []
    for file in range(8):
        target = chess.square(file, rank)
        origin, end = target + step, target - step
        pawn = chess.Piece(chess.PAWN, not board.turn)
        if (
            board.piece_at(end) != pawn
            or board.piece_at(origin)
            or board.piece_at(target)
        ):
            continue
        before = board.copy(stack=False)
        before.turn = not board.turn
        before.remove_piece_at(end)
        before.set_piece_at(origin, pawn)
        move = chess.Move(origin, end)
        if before.is_valid() and before.is_legal(move):
            before.push(move)
            if before.has_legal_en_passant():
                targets.append(target)
    return targets[0] if len(targets) == 1 else None


def positions(observed, turn=None):
    """Reconstruct plausible rights only when joining without move history."""
    if len(observed) != 64 or observed.count("K") != 1 or observed.count("k") != 1:
        return []
    board = chess.Board(None)
    for square, label in zip(chess.SQUARES_180, observed):
        if label != ".":
            board.set_piece_at(square, chess.Piece.from_symbol(label))
    board.castling_rights = chess.BB_CORNERS
    board.castling_rights = board.clean_castling_rights()
    options = []
    for side in (chess.WHITE, chess.BLACK):
        board.turn = side
        if (turn is None or turn == side) and board.is_valid():
            candidate = board.copy()
            candidate.ep_square = infer_ep(candidate)
            options.append(candidate)
    return options


def opening_position(observed, turn=None):
    """Find a short legal route to the visible pieces, bounded for screen polling."""
    board = chess.Board()
    target = chess.Board(None)
    for square, label in zip(chess.SQUARES_180, observed, strict=True):
        if label != ".":
            target.set_piece_at(square, chess.Piece.from_symbol(label))

    def missing(side):
        return sum(
            (
                target.pieces_mask(kind, side) & ~board.pieces_mask(kind, side)
            ).bit_count()
            for kind in chess.PIECE_TYPES
        )

    # Castling cannot occur within either player's first three moves.
    # Each move can therefore put at most one missing piece in place.
    budget = 3500

    def reach(remaining):
        nonlocal budget
        budget -= 1
        if not remaining:
            return board.copy() if layout(board) == observed else None
        needed = missing(board.turn)
        available = (remaining + 1) // 2
        if needed > available or missing(not board.turn) > remaining // 2:
            return None
        for move in board.legal_moves:
            if budget <= 0:
                return None
            if needed == available and target.piece_at(
                move.to_square
            ) != board.piece_at(move.from_square):
                continue
            board.push(move)
            try:
                result = reach(remaining - 1)
                if result is not None:
                    return result
            finally:
                board.pop()
        return None

    # Start at the minimum implied by piece placement, rather than trying
    # every possible alternating history after a missed frame.
    minimum = max(2 * missing(chess.WHITE) - 1, 2 * missing(chess.BLACK))
    if not 1 <= minimum <= 6:
        return None
    for count in range(minimum, min(6, minimum + 2) + 1):
        if turn is not None and turn != (count % 2 == 0):
            continue
        result = reach(count)
        if result is not None:
            return result
    return None


class Tracker:
    def __init__(self, depth, turn=None, analysis=None):
        self.waiting_announced = False
        self.bottom = None
        self.alternate = None
        self.marks = ()
        self.analysis = analysis
        self.publish = analysis.submit if analysis else report
        self.depth = depth
        self.turn = turn
        self.starting = layout(chess.Board())
        self.board = None
        self.pending = []
        self.paused = False

    def set_orientation(self, flipped):
        self.bottom = chess.BLACK if flipped else chess.WHITE

    def set_highlight(self, marks):
        # Ignore our own overlay while tracking a known position.
        self.marks = marks if self.board is None else ()

    def resolve(self, observed):
        """Complete a partial frame only if one reachable layout fits all known squares."""
        if (
            (self.board is None and not self.pending)
            or len(observed) != 64
            or not 1 <= observed.count("?") <= 2
        ):
            return observed
        known = [(i, p) for i, p in enumerate(observed) if p != "?"]

        def fits(candidate):
            return all(candidate[i] == p for i, p in known)

        # A pending position has two possible turns but one shared layout.
        boards = [self.board] if self.board is not None else self.pending
        current = layout(boards[0])
        result = current if fits(current) else None
        for board in boards:
            for move in board.legal_moves:
                board.push(move)
                try:
                    candidate = layout(board)
                finally:
                    board.pop()
                if fits(candidate):
                    if result is not None and candidate != result:
                        return observed
                    result = candidate
        return result or observed

    def invalidate(self):
        if self.analysis:
            self.analysis.cancel()
        self.paused = True

    def accept(self, observed):
        if "?" in observed:
            self.invalidate()
            return False
        if self.board is not None and observed == layout(self.board):
            if self.paused:
                self.publish(self.board, self.depth)
                self.paused = False
            return True
        if observed == self.starting:
            self.board = chess.Board()
            self.alternate = None
            self.pending = []
            print("Starting position recognized.", flush=True)
        elif self.board is not None:
            # A mistaken label on one cell cannot represent a complete move.
            # Keep the confirmed turn, move stack and special rights.
            if sum(a != b for a, b in zip(observed, layout(self.board))) == 1:
                self.invalidate()
                return False
            move = match_move(self.board, observed)
            if move is None and self.alternate is not None:
                # A legal reply by the other color corrects a wrong initial guess.
                move = match_move(self.alternate, observed)
                if move is not None:
                    self.board = self.alternate
            if move is not None:
                self.alternate = None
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
                            print(
                                "Recommendation paused. Waiting for a valid board.",
                                flush=True,
                            )
                        self.paused = True
                        return False
                    pair = recover_pair(self.board, observed)
                    if pair:
                        print("Recovered", self.board.variation_san(pair), flush=True)
                        for step in pair:
                            self.board.push(step)
                        self.paused = False
                        self.publish(self.board, self.depth)
                        return True
                    if layout(self.board) != self.starting:
                        self.turn = None  # Initial turn is stale after a jump.
                    self.board = None
                    return self.accept(observed)
        elif self.pending:
            if observed == layout(self.pending[0]):
                if turn_after_highlight(self.pending[0], self.marks) is None:
                    return True
                self.pending = []
                return self.accept(observed)
            # Even a capture changes at least two squares. Do not discard
            # the previous position over one fluctuating classification.
            if sum(a != b for a, b in zip(observed, layout(self.pending[0]))) == 1:
                return False
            for candidate in self.pending:
                move = match_move(candidate, observed)
                if move is not None:
                    candidate.push(move)
                    self.board = candidate
                    self.pending = []
                    break
            else:
                # A second jump while waiting for a turn must replace stale hypotheses.
                if not positions(observed):
                    return False
                self.pending = []
                self.turn = None
                return self.accept(observed)
        else:
            choices = positions(observed, self.turn)
            if not choices:
                return False
            hint = turn_after_highlight(choices[0], self.marks)
            self.alternate = None
            if len(choices) == 2 and self.bottom is not None:
                hint = self.bottom
                self.alternate = next(b for b in choices if b.turn != hint)
            preferred = self.turn if self.turn is not None else hint
            opening = opening_position(observed, preferred)
            if opening is not None:
                self.waiting_announced = False
                self.board = opening
                self.paused = False
                print(
                    "Opening position recognized.",
                    flush=True,
                )
                self.publish(opening, self.depth)
                return True
            if len(choices) > 1 and hint is not None:
                choices = [choice for choice in choices if choice.turn == hint]
            if len(choices) > 1:
                self.pending = choices
                if not self.waiting_announced:
                    print(
                        "Turn unclear. Watching for a move or last-move highlights.",
                        flush=True,
                    )
                    self.waiting_announced = True
                return True
            self.board = choices[0]
        self.waiting_announced = False
        self.paused = False
        self.publish(self.board, self.depth)
        return True


def watch(flipped, depth, turn, text=False, use_bottom=True):
    try:
        from mss import MSS
    except ImportError:  # Older 10.x releases expose only the factory.
        from mss import mss as MSS
    from mss.exception import ScreenShotError

    from monitor import monitor_board

    with (
        overlay(not text, flipped) as markers,
        ThreadPoolExecutor(max_workers=1) as pool,
    ):
        analysis = Analysis(pool, markers)
        tracker = Tracker(depth, turn, analysis)

        def orientation_changed(is_flipped):
            analysis.update_orientation(is_flipped)
            if use_bottom:
                tracker.set_orientation(is_flipped)

        try:
            while True:
                try:
                    with MSS() as screen:
                        monitor_board(
                            screen,
                            tracker.starting,
                            tracker.accept,
                            flipped,
                            invalidate=tracker.invalidate,
                            resolve=tracker.resolve,
                            on_region=analysis.update_region,
                            filter_label=analysis.filter_label,
                            on_orientation=orientation_changed,
                            on_highlight=tracker.set_highlight,
                        )
                except ScreenShotError as error:
                    tracker.invalidate()
                    print(
                        f"Capture unavailable. Check screen recording permission. {error}",
                        flush=True,
                    )
                    time.sleep(5)
        finally:
            analysis.cancel()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--fen", help="Analyze an exact position without screen capture")
    mode.add_argument(
        "--turn",
        choices=["white", "black", "auto", "bottom"],
        default="bottom",
        help="Midgame turn (default bottom, auto uses highlights and legal moves)",
    )
    mode.add_argument("--moves", nargs="*", help="SAN moves from the start")
    parser.add_argument(
        "--text",
        action="store_true",
        help="Use terminal recommendations instead of the macOS overlay",
    )
    orientation = parser.add_mutually_exclusive_group()
    orientation.add_argument(
        "--flipped", action="store_true", default=None, help="Force Black at bottom"
    )
    orientation.add_argument(
        "--white-bottom",
        dest="flipped",
        action="store_false",
        default=None,
        help="Force White at bottom",
    )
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
            watch(
                args.flipped,
                args.depth,
                {"white": True, "black": False}.get(args.turn),
                args.text,
                use_bottom=args.turn == "bottom",
            )
        except KeyboardInterrupt:
            pass
    else:
        game = chess.Board()
        for san in args.moves:
            game.push_san(san)
        report(game, args.depth)
