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
        for name in ("locate", "samples", "calibrate", "recognize", "time.sleep"):
            mock = self.start_patch("monitor." + name)
            setattr(self, name.split(".")[-1], mock)
        self.output = self.start_patch("builtins.print")

    def test_wait_then_track(self):
        self.locate.side_effect = [None, None, "bad", "board"]
        self.calibrate.side_effect = [ValueError(), {}]
        self.recognize.return_value = "start"
        accept = Mock(side_effect=KeyboardInterrupt)
        with self.assertRaises(KeyboardInterrupt):
            monitor_board(self.screen, "start", accept)
        self.assertEqual(self.output.call_count, 2)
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
        self.assertEqual(self.output.call_count, 4)

    def test_rescan_after_loss(self):
        self.locate.side_effect = ["board", None, KeyboardInterrupt]
        self.recognize.return_value = "hidden"
        with self.assertRaises(KeyboardInterrupt):
            monitor_board(self.screen, "start", lambda _: False)
        self.assertEqual(self.locate.call_count, 3)
