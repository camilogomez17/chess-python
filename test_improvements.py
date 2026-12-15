import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
from io import StringIO
from threading import Event
from unittest.mock import patch

import chess

from main import Analysis, Tracker, layout, search
from vision import recognize


class Improvements(unittest.TestCase):
    def test_opening(self):
        board = chess.Board()
        self.assertIn(board.san(search(board, 2)[1]), {"e4", "d4", "Nf3", "Nc3"})

    def test_poisoned_pawn(self):
        board = chess.Board("4k3/8/4p3/3p4/8/8/8/3QK3 w - - 0 1")
        self.assertNotEqual(board.san(search(board, 1)[1]), "Qxd5")

    def test_ambiguous_and_unknown(self):
        examples = {"P": {bytes([100])}, "B": {bytes([120])}}
        self.assertEqual(recognize(examples, [bytes([110]), bytes([220])]), "??")

    @patch("main.report")
    def test_second_jump_before_turn_known(self, report):
        tracker = Tracker(1)
        board = chess.Board()
        for san in ("e4", "e5", "Nf3", "d6", "Bc4", "Be7", "O-O"):
            board.push_san(san)
        tracker.accept(layout(board))
        board.push_san("Nc6")
        board.push_san("d3")
        tracker.accept(layout(board))
        report.assert_not_called()
        board.push_san("a6")
        tracker.accept(layout(board))
        report.assert_called_once()
        self.assertEqual(layout(tracker.board), layout(board))

    def test_stale_worker_cannot_publish(self):
        started, release = Event(), Event()
        output = StringIO()

        def slow(board, depth, stop):
            if board.turn == chess.WHITE:
                started.set()
                release.wait(2)
                return "obsolete"
            return "current"

        with (
            redirect_stdout(output),
            patch("main.recommendation", slow),
            ThreadPoolExecutor(1) as pool,
        ):
            worker = Analysis(pool)
            board = chess.Board()
            first = worker.submit(board, 2)
            self.assertTrue(started.wait(2))
            board.push_san("e4")
            second = worker.submit(board, 2)
            release.set()
            first.result(timeout=3)
            second.result(timeout=3)
        self.assertEqual(output.getvalue().strip(), "current")
