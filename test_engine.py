import unittest

import chess

from main import layout, match_move, search


class EngineTests(unittest.TestCase):
    def test_tracking(self):
        board = chess.Board()
        self.assertTrue(layout(board).startswith("rnbqkbnr"))
        for san in ["e4", "e5", "Nf3", "Nc6", "Bc4", "Nf6", "O-O"]:
            after = board.copy()
            expected = after.push_san(san)
            self.assertEqual(match_move(board, layout(after)), expected)
            board.push(expected)
        self.assertIsNone(match_move(board, "." * 64))

    def test_mate_and_restoration(self):
        board = chess.Board()
        for san in ["f3", "e5", "g4"]:
            board.push_san(san)
        before = board.fen()
        score, move = search(board, 2)
        self.assertEqual(board.fen(), before)
        self.assertEqual(board.san(move), "Qh4#")
        self.assertGreater(score, 90000)
