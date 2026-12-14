import unittest
from types import SimpleNamespace

from detect import locate


def screen(boards, scale=1):
    width, height = 1000 * scale, 800 * scale
    data = bytearray(width * height * 3)
    for left, top, size in boards:
        for row in range(8):
            for col in range(8):
                x = round((left + col * size / 8) * scale)
                y = round((top + row * size / 8) * scale)
                end = round((left + (col + 1) * size / 8) * scale)
                bottom = round((top + (row + 1) * size / 8) * scale)
                color = (b"abc", b"xyz")[(row + col) % 2]
                for line in range(y, bottom):
                    start = (line * width + x) * 3
                    data[start:start + (end - x) * 3] = color * (end - x)
                    if row in (0, 1, 6, 7) and y + 4 < line < bottom - 4:
                        data[start + 12:start + (end - x) * 3 - 12] = b"PPP" * (end - x - 8)
    frame = SimpleNamespace(width=width, height=height, rgb=bytes(data))
    return locate(frame, dict(width=1000, height=800, left=0, top=0))


class DetectionTests(unittest.TestCase):
    def test_sizes_and_scaling(self):
        for size, scale in [(128, 1), (640, 1), (515, 1), (480, 2)]:
            with self.subTest(size=size, scale=scale):
                region = screen([(83, 55, size)], scale)
                self.assertIsNotNone(region)
                for actual, expected in zip(region, (83, 55, 83 + size, 55 + size)):
                    self.assertAlmostEqual(actual, expected, delta=2)

    def test_fallback(self):
        self.assertIsNone(screen([]))
        self.assertIsNone(screen([(30, 40, 256), (500, 200, 320)]))
