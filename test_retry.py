import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from monitor import monitor_board
from vision import retry_unclear


class RetryTests(unittest.TestCase):
    def test_pixel_offset_on_f8(self):
        # A narrow sampling artifact hides the piece only at the original alignment.
        class Frame:
            width = height = 502

            def pixel(self, x, y):
                if (
                    335 <= x <= 354
                    and 20 <= y <= 41
                    and x not in (337, 341, 345, 349, 352)
                ):
                    return (0, 0, 0)
                return (128, 128, 128)

        from vision import sample_square

        frame = Frame()
        templates = {"b": [sample_square(frame, 5, dx=1)], ".": [bytes([128]) * 432]}
        observed = "." * 5 + "?" + "." * 58
        self.assertEqual(retry_unclear(frame, False, templates, observed)[5], "b")

    def test_f8_vote_and_tie(self):
        frame = SimpleNamespace(width=502, height=502)
        observed = "." * 5 + "?" + "." * 58
        with (
            patch("vision.sample_square", return_value=b"x") as sample,
            patch("vision.recognize", side_effect=["bb?bb?b?", "bbbbrrrr"]),
        ):
            self.assertEqual(retry_unclear(frame, False, {}, observed)[5], "b")
            self.assertEqual(sample.call_count, 8)
            self.assertEqual(retry_unclear(frame, False, {}, observed), observed)

    def test_repeated_f8_and_recovery(self):
        screen = Mock(monitors=[None, "display"])
        observed = "." * 5 + "?" + "." * 58
        accept = Mock(side_effect=[True, KeyboardInterrupt])
        with (
            patch("monitor.profile_store.load", return_value={"k": []}),
            patch("monitor.samples"),
            patch("monitor.starting_occupancy", return_value=False),
            patch(
                "monitor.locate", side_effect=[(38, 231, 540, 733), (38, 232, 539, 733)]
            ),
            patch("monitor.time.sleep"),
            patch("builtins.print") as output,
            patch("monitor.retry_unclear", return_value=observed),
            patch("monitor.recognize", side_effect=[observed] * 17 + ["valid"] * 3),
        ):
            with self.assertRaises(KeyboardInterrupt):
                monitor_board(screen, "start", accept)
        messages = [call.args[0] for call in output.call_args_list]
        self.assertEqual(sum("f8" in msg for msg in messages), 1)
        self.assertEqual(sum("Tracking" in msg for msg in messages), 1)
        self.assertIn("Board recognition resumed.", messages)
        self.assertTrue(all(call.args == ("valid",) for call in accept.call_args_list))
