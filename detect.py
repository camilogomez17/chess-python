"""Locate a flat, two-color board using its four empty starting ranks."""
from itertools import groupby


def candidates(line):
    # Six complete interior squares suffice even if the outer edges have labels.
    runs = []
    start = 0
    for color, pixels in groupby(line):
        width = sum(1 for _ in pixels)
        runs.append((start, width, color))
        start += width
        if width < 14:
            runs.clear()
            continue
        if len(runs) < 6:
            continue
        runs = runs[-6:]
        a, b = runs[0][2], runs[1][2]
        if any(c != (a, b)[i % 2] or abs(w - width) > 2
               for i, (_, w, c) in enumerate(runs)):
            continue
        if max(abs(x - y) for x, y in zip(a, b)) < 18:
            continue
        step = (start - runs[0][0]) / 6
        yield round(runs[0][0] - step), step, a, b


def locate(frame, monitor):
    rgb = frame.rgb
    width, height = frame.width, frame.height
    sx, sy = width / monitor["width"], height / monitor["height"]

    def pixel(x, y):
        pos = 3 * (y * width + x)
        return rgb[pos:pos + 3]

    found = []
    for y in range(0, height, 8):
        line = (pixel(x, y) for x in range(width))
        for left, step, a, b in candidates(line):
            size = round(8 * step)
            if left < -1 or left + size > width + 1 or size / sx < 127:
                continue
            left = max(0, min(left, width - size))
            # Find the nearest upper edge of this empty square.
            x = round(left + 1.5 * step)
            edge = y
            while edge > 0 and y - edge <= step + 2 and pixel(x, edge - 1) == a:
                edge -= 1
            for rank in range(2, 6):
                top = round(edge - rank * step)
                if top < -1 or top + size > height + 1:
                    continue
                top = max(0, min(top, height - size))
                if any(abs(left - l) <= 3 and abs(top - t) <= 3
                       and abs(size - s) <= 3 for l, t, s in found):
                    continue
                # Center samples check the empty ranks. Near-corner samples
                # also check the background behind pieces on the outer ranks.
                def matches(row, col, offset):
                    color = pixel(round(left + (col + offset) * step),
                                  round(top + (row + offset) * step))
                    return color == (a, b)[(row + col + rank + 1) % 2]

                if not all(matches(r, c, 0.5) for r in range(2, 6) for c in range(8)):
                    continue
                if sum(any(matches(r, c, offset) for offset in (2 / step, 0.1))
                       for r in (0, 1, 6, 7) for c in range(8)) >= 24:
                    found.append((left, top, size))
                    if len(found) > 1:
                        return None
    if not found:
        return None
    left, top, size = found[0]
    x = monitor["left"] + round(left / sx)
    y = monitor["top"] + round(top / sy)
    return x, y, x + round(size / sx), y + round(size / sy)
