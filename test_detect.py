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
                    data[start : start + (end - x) * 3] = color * (end - x)
                    if row in (0, 1, 6, 7) and y + 4 < line < bottom - 4:
                        data[start + 12 : start + (end - x) * 3 - 12] = b"PPP" * (
                            end - x - 8
                        )
    frame = SimpleNamespace(width=width, height=height, rgb=bytes(data))
    return locate(frame, {"width": 1000, "height": 800, "left": 0, "top": 0})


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

    def test_wood_midgame(self):
        width, height = 2048, 1331
        data = bytearray([45]) * (width * height)
        for j in range(924):
            row, y = divmod(j * 8, 924)
            for i in range(924):
                col, x = divmod(i * 8, 924)
                value = (190 if (row + col) % 2 == 0 else 100) + (i * 7 + j) % 19
                if (row, col) in ((1, 6), (7, 0)) and min(x, y, 924 - x, 924 - y) < 45:
                    value = 80
                if (row + col) % 3 == 0 and (x - 462) ** 2 + (y - 462) ** 2 < 300**2:
                    value = 5 if row < 4 else 250
                data[(278 + j) * width + 76 + i] = value
        rgb = bytearray(len(data) * 3)
        rgb[1::3] = data
        frame = SimpleNamespace(width=width, height=height, rgb=rgb)
        region = locate(frame, {"width": width, "height": height, "left": 0, "top": 0})
        self.assertIsNotNone(region)
        for actual, expected in zip(region, (76, 278, 1000, 1202)):
            self.assertAlmostEqual(actual, expected, delta=2)
