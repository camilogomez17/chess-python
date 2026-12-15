import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
from io import StringIO

import chess

from main import Analysis
from overlay import Markers, square_rect


class OverlayTests(unittest.TestCase):
    def test_orientation(self):
        crop = (38, 232, 539, 733)
        self.assertEqual(square_rect(crop, chess.A8, False), (38, 232, 62.625, 62.625))
        self.assertEqual(
            square_rect(crop, chess.H1, True), square_rect(crop, chess.A8, False)
        )
        self.assertEqual(
            square_rect(crop, chess.E4, True), square_rect(crop, chess.D5, False)
        )

    def test_search_draws_then_clears(self):
        stream, terminal = StringIO(), StringIO()
        with redirect_stdout(terminal), ThreadPoolExecutor(1) as pool:
            analysis = Analysis(pool, Markers(stream, False))
            analysis.update_region((0, 0, 800, 800))
            game = chess.Board()
            for move in ("f3", "e5", "g4"):
                game.push_san(move)
            analysis.submit(game, 2).result(timeout=3)
            analysis.cancel()
        draw, clear = stream.getvalue().splitlines()
        self.assertEqual(
            list(map(float, draw.split()[:8])), [300, 0, 100, 100, 700, 400, 100, 100]
        )
        self.assertEqual(draw.split()[8], "Qh4#")
        self.assertEqual(clear, "clear")
        self.assertEqual(terminal.getvalue(), "")

    def test_promotion(self):
        stream = StringIO()
        markers = Markers(stream, False)
        markers.region = (0, 0, 800, 800)
        markers.show(chess.Move.from_uci("e7e8q"), "e8=Q+")
        self.assertEqual(stream.getvalue().split()[-1], "e8=Q+")

    def test_markers_stay_outside_sampling_area(self):
        for size in (128, 501, 502, 924):
            width = size / 8
            stroke = max(1, min(5, width * 0.06))
            self.assertLess(stroke, width / 8 - max(1, round(size / 512)) + 0.01)

    def test_label_does_not_trigger_new_position(self):
        analysis = Analysis(None)
        position = "." * 64
        analysis.covered = (28, position)
        obscured = "." * 28 + "?" + "." * 35
        self.assertEqual(analysis.filter_label(obscured), position)
        changed = "K" + obscured[1:]
        self.assertEqual(analysis.filter_label(changed), changed)
