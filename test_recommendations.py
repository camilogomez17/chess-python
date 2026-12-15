import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch

import chess

from main import Tracker, layout, report


class Recommendations(unittest.TestCase):
    def test_refresh_rewind_and_finish(self):
        game = chess.Board()
        tracker = Tracker(2)
        output = StringIO()
        with redirect_stdout(output):
            tracker.accept(layout(game))
            for move in ("f3", "e5", "g4", "Qh4#"):
                game.push_san(move)
                tracker.accept(layout(game))
                tracker.accept(layout(game))
            game.pop()
            tracker.accept(layout(game))
        lines = output.getvalue().splitlines()
        self.assertEqual(sum("best move" in line for line in lines), 5)
        self.assertIn("Game over 0-1", lines)
        self.assertEqual(lines[-1], "Black best move  Qh4#")

    def test_standard_notation(self):
        for moves, san in [
            ((), "Nf3"),
            (("e4", "d5"), "exd5"),
            (("e4", "e5", "Nf3", "Nc6", "Bc4", "Nf6"), "O-O"),
        ]:
            board = chess.Board()
            for move in moves:
                board.push_san(move)
            with patch("main.search", return_value=(0, board.parse_san(san))):
                output = StringIO()
                with redirect_stdout(output):
                    report(board, 2)
                self.assertEqual(output.getvalue().strip(), f"White best move  {san}")

    @patch("main.report")
    def test_jump_waits_for_turn(self, report_mock):
        tracker = Tracker(1)
        game = chess.Board()
        game.push_san("e4")
        tracker.accept(layout(game))
        game.push_san("e5")
        tracker.accept(layout(game))
        report_mock.reset_mock()
        for san in ("Nf3", "Nc6"):
            game.push_san(san)
        tracker.accept(layout(game))
        report_mock.assert_not_called()
        game.push_san("Bb5")
        tracker.accept(layout(game))
        report_mock.assert_called_once()
        self.assertFalse(tracker.board.turn)

    @patch("main.report")
    def test_opening_after_two_moves(self, report):
        board = chess.Board()
        board.push_san("Nh3")
        board.push_san("e6")
        tracker = Tracker(3)
        tracker.accept(layout(board))
        tracker.accept(layout(board))
        report.assert_called_once()
        self.assertEqual(tracker.board.fen(), board.fen())
        self.assertEqual(tracker.board.move_stack, board.move_stack)

    @patch("main.report")
    def test_first_move_and_explicit_turn(self, report):
        board = chess.Board()
        board.push_san("e4")
        tracker = Tracker(1)
        tracker.accept(layout(board))
        self.assertEqual(tracker.board.ep_square, chess.E3)
        self.assertEqual(tracker.board.turn, chess.BLACK)
        override = Tracker(1, chess.WHITE)
        override.accept(layout(board))
        self.assertTrue(override.board.turn)
