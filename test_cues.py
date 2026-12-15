import unittest
from unittest.mock import patch

import chess

from cues import highlighted, orientation, turn_after_highlight
from main import Tracker, layout


class Frame:
    width = height = 800

    def __init__(self, marked):
        self.marked = marked

    def pixel(self, x, y):
        row, col = y // 100, x // 100
        if (
            row * 8 + col in self.marked
            and min(x % 100, y % 100, 99 - x % 100, 99 - y % 100) < 6
        ):
            return (245, 65, 75)
        return (213, 183, 136) if (row + col) % 2 == 0 else (130, 90, 54)


class CueTests(unittest.TestCase):
    def test_piece_color(self):
        def tile(v):
            return bytes([140] * 108 + [v] * 216 + [140] * 108)

        tiles = [tile(15)] * 16 + [tile(140)] * 32 + [tile(246)] * 16
        self.assertIs(orientation(tiles), False)
        self.assertIs(orientation(tiles[::-1]), True)
        self.assertIsNone(orientation([tile(140)] * 64))

    def test_border_rotation(self):
        self.assertEqual(highlighted(Frame({12, 28}), False), (12, 28))
        self.assertEqual(highlighted(Frame({51, 35}), True), (12, 28))
        self.assertFalse(highlighted(Frame({12, 28, 1}), False))

    @patch("main.report")
    def test_midgame(self, report):
        board = chess.Board()
        for san in ("e4", "e5", "Nf3"):
            board.push_san(san)
        tracker = Tracker(2)
        tracker.set_highlight((62, 45))
        tracker.accept(layout(board))
        report.assert_called_once()
        self.assertFalse(tracker.board.turn)
        tracker.set_highlight((1, 18))
        self.assertFalse(tracker.marks)
        self.assertIsNone(turn_after_highlight(board, (45, 52)))
        manual = Tracker(2, chess.WHITE)
        manual.set_highlight((62, 45))
        manual.accept(layout(board))
        self.assertTrue(manual.board.turn)

    @patch("main.report")
    def test_late_highlight(self, report):
        board = chess.Board()
        for san in ("e4", "c5", "Nf3", "Nc6", "Bc4", "e6", "O-O", "d6"):
            board.push_san(san)
        tracker = Tracker(2)
        tracker.accept(layout(board))
        report.assert_not_called()
        tracker.set_highlight((11, 19))
        tracker.accept(layout(board))
        self.assertTrue(tracker.board.turn)
        report.assert_called_once()
