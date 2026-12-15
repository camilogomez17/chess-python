import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import chess

from main import Tracker, layout, positions, search
from profile_store import load, save
from vision import recognize


class MidgameTests(unittest.TestCase):
    def setUp(self):
        self.game = chess.Board()
        for san in ("f3", "e5", "g4"):
            self.game.push_san(san)

    @patch("main.report")
    def test_known_turn(self, report):
        tracker = Tracker(2, chess.BLACK)
        self.assertTrue(tracker.accept(layout(self.game)))
        report.assert_called_once()
        self.assertFalse(tracker.board.castling_rights)
        self.assertIsNone(tracker.board.ep_square)
        move = search(tracker.board, 2)[1]
        self.assertEqual(tracker.board.san(move), "Qh4#")
        tracker.accept(layout(self.game))
        report.assert_called_once()

    @patch("main.report")
    def test_infer_after_move(self, report):
        tracker = Tracker(2)
        tracker.accept(layout(self.game))
        report.assert_not_called()
        self.game.push_san("Nc6")
        self.assertTrue(tracker.accept(layout(self.game)))
        self.assertTrue(tracker.board.turn)
        report.assert_called_once()

    @patch("main.report")
    def test_jump_after_calibration(self, report):
        tracker = Tracker(2, chess.BLACK)
        tracker.accept(tracker.starting)
        self.assertTrue(tracker.accept(layout(self.game)))
        self.assertFalse(tracker.board.turn)

    def test_invalid_and_checked(self):
        self.assertEqual(positions("." * 64), [])
        self.game.push_san("Qh4#")
        choices = positions(layout(self.game))
        self.assertEqual(len(choices), 1)
        self.assertTrue(choices[0].is_checkmate())

    def test_profile_round_trip(self):
        with (
            TemporaryDirectory() as tmp,
            patch("profile_store.FILE", Path(tmp) / "tiles"),
        ):
            self.assertIsNone(load())
            learned = {key: {bytes([i]) * 432} for i, key in enumerate(".KQRBNPkqrbnp")}
            save(learned)
            self.assertEqual(load(), learned)

    def test_change_square_color(self):
        def tile(bg, piece):
            return bytes([bg] * 144 + [piece] * 144 + [bg] * 144)

        samples = {"K": {tile(190, 255)}, "k": {tile(110, 0)}, ".": {tile(110, 110)}}
        self.assertEqual(recognize(samples, [tile(110, 255), tile(190, 0)]), "Kk")
