import unittest
from unittest.mock import Mock, patch

from monitor import monitor_board


class MonitorTests(unittest.TestCase):
    def start_patch(self, name):
        item = patch(name)
        self.addCleanup(item.stop)
        return item.start()

    def setUp(self):
        self.screen = Mock(monitors=[None, "display"])
        for name in (
            "starting_mismatches",
            "starting_occupancy",
            "locate",
            "samples",
            "calibrate",
            "recognize",
            "time.sleep",
        ):
            mock = self.start_patch("monitor." + name)
            setattr(self, name.split(".")[-1], mock)
        self.load = self.start_patch("monitor.profile_store.load")
        self.load.return_value = None
        self.save = self.start_patch("monitor.profile_store.save")
        self.output = self.start_patch("builtins.print")

    def test_wait_then_track(self):
        self.locate.side_effect = [None, None, "bad", "board"]
        self.calibrate.side_effect = [ValueError(), {}]
        self.recognize.return_value = "start"
        accept = Mock(side_effect=KeyboardInterrupt)
        with self.assertRaises(KeyboardInterrupt):
            monitor_board(self.screen, "start", accept)
        self.assertEqual(self.output.call_count, 4)
        self.assertEqual(self.sleep.call_count, 5)
        accept.assert_called_once_with("start")

    def test_temporary_obstruction(self):
        self.locate.return_value = "board"
        self.recognize.side_effect = ["hidden"] * 12 + ["game"] * 3
        accept = Mock(side_effect=[False] * 11 + [True, KeyboardInterrupt])
        with self.assertRaises(KeyboardInterrupt):
            monitor_board(self.screen, "start", accept)
        self.assertEqual(self.locate.call_count, 1)
        self.assertEqual(self.calibrate.call_count, 1)
        self.assertEqual(self.output.call_count, 2)

    def test_rescan_after_loss(self):
        self.locate.side_effect = ["board", None, KeyboardInterrupt]
        self.recognize.return_value = "hidden"
        with self.assertRaises(KeyboardInterrupt):
            monitor_board(self.screen, "start", lambda _: False)
        self.assertEqual(self.locate.call_count, 3)

    def test_midgame_waits_for_calibration(self):
        self.locate.side_effect = ["midgame", "midgame", KeyboardInterrupt]
        self.starting_occupancy.return_value = False
        with self.assertRaises(KeyboardInterrupt):
            monitor_board(self.screen, "start", Mock())
        self.calibrate.assert_not_called()
        self.assertEqual(self.output.call_count, 1)
        self.assertIn("Board detected", self.output.call_args.args[0])

    def test_saved_midgame(self):
        self.load.return_value = {"K": "example"}
        self.starting_occupancy.return_value = False
        self.recognize.return_value = "position"
        accept = Mock(side_effect=KeyboardInterrupt)
        with self.assertRaises(KeyboardInterrupt):
            monitor_board(self.screen, "start", accept)
        self.save.assert_not_called()
        self.calibrate.assert_not_called()
        accept.assert_called_once_with("position")

    def test_one_pixel_jitter_preserves_orientation(self):
        self.load.return_value = {"K": "sample"}
        self.starting_occupancy.return_value = False
        self.locate.side_effect = [(71, 233, 843, 1005), (72, 233, 843, 1004)]
        self.recognize.side_effect = ["noise"] * 14 + ["good"] * 2
        accept = Mock(side_effect=[False] * 12 + [KeyboardInterrupt])
        with (
            patch("monitor.orientation", return_value=True) as detect,
            self.assertRaises(KeyboardInterrupt),
        ):
            monitor_board(self.screen, "start", accept, flipped=None)
        detect.assert_called_once()
        accept.assert_called_with("good")
