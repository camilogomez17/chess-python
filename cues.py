"""Visual evidence for board orientation and the last move."""

from statistics import median

import chess


def orientation(tiles):
    """Use piece interiors on the three ranks nearest each player."""
    scores = []
    for i, tile in enumerate(tiles):
        row = i // 8
        if row in (3, 4):
            continue
        pixels = [sum(tile[j : j + 3]) / 3 for j in range(0, len(tile), 3)]
        bg = median(pixels[k] for k in (0, 11, 132, 143))
        center = [pixels[r * 12 + c] for r in range(3, 10) for c in range(3, 9)]
        white = sum(v > 215 and v > bg + 18 for v in center)
        black = sum(v < 65 and v < bg - 20 for v in center)
        if abs(white - black) >= 6:
            scores.append((1 if white > black else -1) * (1 if row >= 5 else -1))
    if len(scores) < 6 or abs(sum(scores)) < 0.55 * len(scores):
        return None
    return sum(scores) < 0


def highlighted(frame, flipped):
    """Compare each square's border with the normal color for its parity."""
    colors = []
    groups = [[], []]
    for index in range(64):
        row, col = divmod(index, 8)
        edge = []
        for t in (0.22, 0.5, 0.78):
            for x, y in ((0.03, t), (0.97, t), (t, 0.03), (t, 0.97)):
                edge.append(
                    frame.pixel(
                        int((col + x) * frame.width / 8),
                        int((row + y) * frame.height / 8),
                    )
                )
        color = tuple(median(channel) for channel in zip(*edge))
        groups[(row + col) % 2].append(color)
        colors.append(color)
    normal = [tuple(median(channel) for channel in zip(*group)) for group in groups]
    marked = []
    for i, rgb in enumerate(colors):
        bg = normal[(i // 8 + i % 8) % 2]
        if max(abs(a - b) for a, b in zip(rgb, bg)) >= 48:
            marked.append(63 - i if flipped else i)
    return tuple(sorted(marked)) if len(marked) == 2 else ()


def turn_after_highlight(board, marked):
    """Check that the occupied endpoint could have been reached from the empty one."""
    if len(marked) != 2:
        return None
    start, end = (chess.square_mirror(i) for i in marked)
    if board.piece_at(start):
        start, end = end, start
    piece = board.piece_at(end)
    if not piece or board.piece_at(start):
        return None
    if piece.piece_type == chess.PAWN:
        direction = 8 if piece.color else -8
        delta = end - start
        if delta == 2 * direction:
            if chess.square_rank(start) != (1 if piece.color else 6) or board.piece_at(
                start + direction
            ):
                return None
        elif delta != direction and start not in chess.SquareSet(
            chess.BB_PAWN_ATTACKS[not piece.color][end]
        ):
            return None
    elif start not in board.attacks(end):
        return None
    return not piece.color
