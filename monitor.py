"""Polling without windows, input hooks or prompts."""
import time

from detect import locate
from vision import calibrate, recognize, samples


def monitor_board(screen, starting, accept, flipped=False):
    region = templates = previous = status = None
    last_region = None
    misses = 0

    def announce(message):
        nonlocal status
        if status != message:
            print(message, flush=True)
            status = message

    while True:
        if region is None:
            announce("Looking for one visible starting board on the primary display…")
            if last_region is not None:
                # Resume a temporarily obscured game without relearning its pieces.
                first = recognize(templates, samples(screen.grab(last_region), flipped))
                time.sleep(0.15)
                second = recognize(templates, samples(screen.grab(last_region), flipped))
                if first == second and accept(second):
                    region = last_region
                    misses = 0
                    previous = second
                    announce(f"Tracking board at {region}")
                    continue
            monitor = screen.monitors[1]
            candidate = locate(screen.grab(monitor), monitor)
            if candidate is None:
                time.sleep(1)
                continue
            tiles = samples(screen.grab(candidate), flipped)
            try:
                learned = calibrate(tiles, starting)
            except ValueError:
                time.sleep(1)
                continue
            region, templates = candidate, learned
            previous = None
            misses = 0
            announce(f"Tracking board at {region}")

        time.sleep(0.15)
        current = recognize(templates, samples(screen.grab(region), flipped))
        if current != previous:
            previous = current
        else:
            # The consumer accepts the current position or a legal successor.
            if accept(current):
                misses = 0
                continue
        misses += 1
        if misses >= 12:
            last_region = region
            region = None
