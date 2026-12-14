import unittest
from selection import square
from vision import calibrate, recognize, samples


class Frame:
    width = height = 128

    def pixel(self, x, y):
        return (x // 16, y // 16, 0)


class VisionTests(unittest.TestCase):
    def test_orientation(self):
        tiles = samples(Frame())
        self.assertEqual(len(tiles), 64)
        self.assertEqual(tiles[0][:3], bytes([0, 0, 0]))
        self.assertEqual(samples(Frame(), True), tiles[::-1])

    def test_classification(self):
        templates = calibrate([bytes([0]), bytes([255])], ".P")
        self.assertEqual(recognize(templates, [bytes([245]), bytes([4])]), "P.")

    def test_ambiguous(self):
        with self.assertRaisesRegex(ValueError, "a8 and b8"):
            calibrate([b"x", b"x"], ".P")

    def test_selection(self):
        self.assertEqual(square((10, 20), (650, 662)), (10, 20, 650, 660))
        with self.assertRaises(ValueError):
            square((100, 100), (50, 50))
