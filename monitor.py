"""Polling without windows, input hooks or prompts."""

import time

import profile_store
from detect import locate
from vision import (
    calibrate,
    recognize,
    retry_unclear,
    samples,
    starting_mismatches,
    starting_occupancy,
)


def monitor_board(
    screen,
    starting,
    accept,
    flipped=False,
    invalidate=None,
    resolve=None,
    on_region=None,
    filter_label=None,
):
    region = templates = previous = status = None
    saved = profile_store.load()
    last_region = None
    waiting = False
    misses = 0

    def announce(message):
        nonlocal status
        if status != message:
            print(message, flush=True)
            status = message

    while True:
        if region is None:
            if last_region is not None:
                # Resume a temporarily obscured game without relearning its pieces.
                first = recognize(templates, samples(screen.grab(last_region), flipped))
                time.sleep(0.15)
                second = recognize(
                    templates, samples(screen.grab(last_region), flipped)
                )
                if first == second and resolve is not None:
                    second = first = resolve(second)
                if first == second and "?" not in second and accept(second):
                    region = last_region
                    misses = 0
                    previous = second
                    announce(f"Tracking board at {region}")
                    continue
            monitor = screen.monitors[1]
            candidate = locate(screen.grab(monitor), monitor)
            if candidate is None:
                announce("Scanning primary display for one chessboard…")
                time.sleep(1)
                continue
            if on_region is not None:
                on_region(candidate)
            # Tiny coordinate changes can come from rounding a scaled display.
            same_crop = (
                waiting
                and last_region is not None
                and all(abs(a - b) <= 2 for a, b in zip(candidate, last_region))
            )
            if same_crop and not starting_occupancy(
                samples(screen.grab(candidate), flipped)
            ):
                region = candidate
                previous = None
                misses = 0
                continue
            waiting = False
            tiles = samples(screen.grab(candidate), flipped)
            if starting_occupancy(tiles):
                try:
                    learned = calibrate(tiles, starting)
                except ValueError:
                    announce("Board detected. Waiting for distinguishable pieces.")
                    time.sleep(1)
                    continue
                profile_store.save(learned)
                saved = learned
                announce(
                    "Starting board learned. You can now open a replay with this theme."
                )
            elif saved:
                learned = saved
            else:
                squares = starting_mismatches(tiles)
                detail = ", ".join(squares[:6])
                announce(
                    f"Board detected. No saved calibration. Open the standard starting "
                    f"position in an analysis tab with this theme. "
                    f"{len(squares)} squares differ, including {detail}."
                )
                time.sleep(1)
                continue
            region, templates = candidate, learned
            previous = None
            misses = 0
            announce(f"Tracking board at {region}")

        time.sleep(0.15)
        frame = screen.grab(region)
        current = recognize(templates, samples(frame, flipped))
        if filter_label is not None:
            current = filter_label(current)
        if "?" in current:
            current = retry_unclear(frame, flipped, templates, current)
            if resolve is not None and "?" in current:
                current = resolve(current)
        if current != previous:
            if invalidate is not None:
                invalidate()
            previous = current
        elif "?" in current:
            unclear = [
                f"{'abcdefgh'[i % 8]}{8 - i // 8}"
                for i, p in enumerate(current)
                if p == "?"
            ]
            waiting = True
            announce(
                "Unclear squares. Retrying "
                + ", ".join(unclear[:5])
                + ". If persistent, show the starting position at the same zoom."
            )
        else:
            # The consumer accepts the current position or a legal successor.
            if accept(current):
                if waiting:
                    announce("Board recognition resumed.")
                    waiting = False
                misses = 0
                continue
        misses += 1
        if misses >= 12:
            last_region = region
            region = None
