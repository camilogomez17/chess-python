import unittest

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

    def test_middle_piece_blocks_starting_calibration(self):
        from vision import starting_occupancy

        empty = bytes([130] * 432)
        piece = bytearray(empty)
        for r in range(3, 10):
            for c in range(3, 9):
                piece[(r * 12 + c) * 3 + 1] = 0
        tiles = [bytes(piece)] * 16 + [empty] * 32 + [bytes(piece)] * 16
        self.assertTrue(starting_occupancy(tiles))
        tiles[24] = bytes(piece)
        self.assertFalse(starting_occupancy(tiles))

    def test_pale_wood(self):
        from vision import starting_mismatches

        wood = bytes([235, 225, 164]) * 144
        white = wood[:144] + bytes([250, 250, 250]) * 48 + wood[288:]
        tiles = [white] * 16 + [wood] * 32 + [white] * 16
        self.assertEqual(starting_mismatches(tiles), [])
        tiles[36] = white
        self.assertEqual(starting_mismatches(tiles), ["e4"])
