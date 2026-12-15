import unittest
from unittest.mock import patch

import chess

from main import Tracker, layout


def hide(board, *names):
    cells = list(layout(board))
    for name in names:
        cells[chess.square_mirror(chess.parse_square(name))] = "?"
    return "".join(cells)


class PartialTests(unittest.TestCase):
    def setUp(self):
        self.tracker = Tracker(2)
        self.board = chess.Board()
        self.tracker.board = self.board

    @patch("main.report")
    def test_replay_with_unclear_destination(self, report):
        self.tracker.publish = report
        moves = "Nh3 e6 Nc3 Nc6 e4 Bb4 d3 d5 Qe2 d4 a3 dxc3 axb4 Nxb4 bxc3 Nc6"
        for move in moves.split():
            self.board.push_san(move)
        before = self.board.fen()
        after = self.board.copy()
        after.push_san("Be3")
        for names in [("e3",), ("e3", "h1")]:
            resolved = self.tracker.resolve(hide(after, *names))
            self.assertEqual(resolved, layout(after))
            self.assertEqual(self.board.fen(), before)
        self.assertTrue(self.tracker.accept(resolved))
        self.assertEqual(self.board.fen(), after.fen())
        report.assert_called_once()

    def test_unchanged(self):
        self.assertEqual(
            self.tracker.resolve(hide(self.board, "f8")), layout(self.board)
        )

    def test_hidden_origin_and_destination_are_ambiguous(self):
        frame = hide(self.board, "e2", "e4")
        self.assertEqual(self.tracker.resolve(frame), frame)

    def test_unreachable_or_obscured(self):
        for frame in ("?" * 64, "?" + "." * 63):
            self.assertEqual(self.tracker.resolve(frame), frame)

    def test_no_history(self):
        frame = hide(self.board, "f8")
        self.assertEqual(Tracker(2).resolve(frame), frame)
