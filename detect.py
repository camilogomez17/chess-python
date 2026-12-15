"""Find repeated grid edges and verify alternating backgrounds."""

from itertools import pairwise
from statistics import median


def axes(lines, length):
    # Count long aligned edges, ignoring small changes from texture.
    votes = [0] * length
    for line in lines:
        for i, (a, b) in enumerate(pairwise(line), 1):
            if abs(a - b) >= 16:
                votes[i] += 1
    peaks = []
    for x in sorted(range(length), key=votes.__getitem__, reverse=True):
        if votes[x] < 5 or len(peaks) >= 80:
            break
        if all(abs(x - p) > 3 for p in peaks):
            peaks.append(x)
    nearby = {p + d for p in peaks for d in range(-2, 3)}
    for first in peaks:
        for last in peaks:
            step = (last - first) / 6
            if step < 15.8 or first < step - 2 or last + step > length + 2:
                continue
            if all(round(first + i * step) in nearby for i in range(1, 6)):
                strength = sum(votes[round(first + i * step)] for i in range(7))
                yield max(0, round(first - step)), step, strength


def locate(frame, monitor):
    width, height = frame.width, frame.height
    green = frame.rgb[1::3]
    rows = (green[y * width : (y + 1) * width] for y in range(0, height, 8))
    cols = (green[x::width] for x in range(0, width, 8))
    xs = list(axes(rows, width))
    if not xs:
        return None
    matches = []
    for top, dy, vy in axes(cols, height):
        for left, dx, vx in xs:
            if abs(dx - dy) > 0.6:
                continue
            size = min(round(4 * (dx + dy)), width - left, height - top)
            # Corners usually expose the square even when a piece covers its center.
            groups = [[], []]
            inset = 2
            for r in range(8):
                for c in range(8):
                    x = left + round(c * size / 8)
                    y = top + round(r * size / 8)
                    offsets = (inset, round(size / 8) - inset - 1)
                    groups[(r + c) % 2].append(
                        median(
                            green[(y + j) * width + x + i]
                            for i in offsets
                            for j in offsets
                        )
                    )
            dark, light = sorted(groups, key=median)
            lo, hi = median(dark), median(light)
            if any(
                sum(abs(v - center) <= 35 for v in group) < 30
                for group, center in ((dark, lo), (light, hi))
            ):
                continue
            mid = (lo + hi) / 2
            if (
                sum(v < mid - 7 for v in dark) < 27
                or sum(v > mid + 7 for v in light) < 27
            ):
                continue
            sx, sy = monitor["width"] / width, monitor["height"] / height
            x = monitor["left"] + round(left * sx)
            y = monitor["top"] + round(top * sy)
            candidate = x, y, x + round(size * sx), y + round(size * sy)
            matches.append((vx + vy, candidate))
    if not matches:
        return None
    _, best = max(matches)
    tolerance = (best[2] - best[0]) / 6
    if any(
        any(abs(a - b) > tolerance for a, b in zip(best, box)) for _, box in matches
    ):
        return None
    return best
