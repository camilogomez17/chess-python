import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch

import chess

from main import Tracker, layout


class JoinTests(unittest.TestCase):
    @patch("main.report")
    def test_start_mid_opening(self, report):
        board = chess.Board()
        for san in ("e4", "e5", "Nf3", "Nc6", "Bc4", "Bc5"):
            board.push_san(san)
            with self.subTest(san=san):
                report.reset_mock()
                tracker = Tracker(2)
                tracker.accept(layout(board))
                tracker.accept(layout(board))
                report.assert_called_once()
                self.assertEqual(tracker.board.turn, board.turn)
                self.assertEqual(layout(tracker.board), layout(board))

    @patch("main.report")
    def test_noisy_pending_frame(self, report):
        game = chess.Board()
        for san in ("e4", "e5", "Nf3", "Nc6", "Bc4", "Bc5", "O-O"):
            game.push_san(san)
        tracker = Tracker(2)
        frame = layout(game)
        output = StringIO()
        with redirect_stdout(output):
            tracker.accept(frame)
            tracker.accept("." + frame[1:])
            tracker.accept(frame)
            report.assert_not_called()
            game.push_san("d6")
            tracker.accept(layout(game))
        self.assertEqual(output.getvalue().count("Turn unclear"), 1)
        report.assert_called_once()
        self.assertTrue(tracker.board.turn)

    @patch("main.report")
    def test_manual_override(self, report):
        game = chess.Board()
        for san in ("d4", "d5", "Nc3"):
            game.push_san(san)
        tracker = Tracker(2, chess.WHITE)
        tracker.accept(layout(game))
        self.assertTrue(tracker.board.turn)

    @patch("main.report")
    def test_capture_in_opening(self, report):
        game = chess.Board()
        for san in ("e4", "d5", "exd5"):
            game.push_san(san)
        tracker = Tracker(2)
        tracker.accept(layout(game))
        report.assert_called_once()
        self.assertFalse(tracker.board.turn)
