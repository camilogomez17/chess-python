"""Click-through macOS move markers. Only rectangle coordinates go to AppKit."""

import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path

import chess


def square_rect(region, square, flipped):
    left, top, right, bottom = region
    col, row = chess.square_file(square), 7 - chess.square_rank(square)
    if flipped:
        col, row = 7 - col, 7 - row
    width, height = (right - left) / 8, (bottom - top) / 8
    return left + col * width, top + row * height, width, height


class Markers:
    def __init__(self, stream, flipped):
        self.stream = stream
        self.flipped = flipped
        self.region = None

    def show(self, move):
        if move is None or self.region is None:
            print("clear", file=self.stream, flush=True)
            return
        source = square_rect(self.region, move.from_square, self.flipped)
        target = square_rect(self.region, move.to_square, self.flipped)
        promotion = chess.piece_symbol(move.promotion).upper() if move.promotion else ""
        print(*source, *target, promotion, file=self.stream, flush=True)


@contextmanager
def overlay(enabled, flipped):
    if not enabled or sys.platform != "darwin":
        yield None
        return
    script = Path(__file__).with_name("Overlay.swift")
    with subprocess.Popen(
        ["/usr/bin/swift", str(script)], stdin=subprocess.PIPE, text=True
    ) as helper:
        try:
            yield Markers(helper.stdin, flipped)
        finally:
            if helper.poll() is None:
                helper.terminate()
