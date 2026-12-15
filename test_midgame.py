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
        self.assertEqual(tracker.board.castling_rights, chess.BB_CORNERS)
        self.assertFalse(tracker.board.has_legal_en_passant())
        move = search(tracker.board, 2)[1]
        self.assertEqual(tracker.board.san(move), "Qh4#")
        tracker.accept(layout(self.game))
        report.assert_called_once()

    @patch("main.report")
    def test_infer_after_move(self, report):
        tracker = Tracker(2)
        for san in ("Nc6", "e4", "d6", "d3"):
            self.game.push_san(san)
        tracker.accept(layout(self.game))
        report.assert_not_called()
        self.game.push_san("Nf6")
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

    def test_partial_castling_rights(self):
        board = chess.Board("r3k3/8/8/8/8/8/8/4K2R w - - 0 1")
        result = positions(layout(board), chess.WHITE)[0]
        self.assertEqual(result.castling_xfen(), "Kq")
        self.assertTrue(result.is_legal(chess.Move.from_uci("e1g1")))

    def test_ep_both_sides(self):
        for fen, capture in [
            ("4k3/8/8/3pP3/8/8/8/4K3 w - - 0 1", "e5d6"),
            ("4k3/8/8/8/3Pp3/8/8/4K3 b - - 0 1", "e4d3"),
        ]:
            board = chess.Board(fen)
            result = positions(layout(board), board.turn)[0]
            self.assertIn(chess.Move.from_uci(capture), result.generate_legal_ep())
            result.push_san("Kf1" if board.turn else "Kf8")
            self.assertIsNone(result.ep_square)

    def test_impossible_or_ambiguous_ep(self):
        for fen in [
            "4k3/8/8/3pPp2/8/8/8/4K3 w - - 0 1",
            "4k3/3p4/8/3pP3/8/8/8/4K3 w - - 0 1",
            "k3r3/8/8/3pP3/8/8/8/4K3 w - - 0 1",
        ]:
            board = chess.Board(fen)
            self.assertIsNone(positions(layout(board), chess.WHITE)[0].ep_square)
