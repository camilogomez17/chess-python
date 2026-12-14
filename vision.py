"""Learn square appearances from a standard starting position."""


def samples(frame, flipped=False):
    # Sample the inner 75% to avoid coordinates and borders.
    result = []
    for row in range(8):
        for col in range(8):
            pixels = []
            for y in range(2, 14):
                for x in range(2, 14):
                    point = (int((col + x / 16) * frame.width / 8),
                             int((row + y / 16) * frame.height / 8))
                    pixels.extend(frame.pixel(*point))
            result.append(bytes(pixels))
    return result[::-1] if flipped else result


def signature(tile):
    """Reduce the effect of a piece changing background squares."""
    if len(tile) != 432:
        return tile
    from statistics import median
    green = tile[1::3]
    bg = median(green[j] for j in (0, 1, 10, 11, 132, 133, 142, 143))
    return bytes(128 if abs(v - bg) < 34 else v for v in green)


def recognize(templates, current):
    features = {k: {signature(t) for t in group} for k, group in templates.items()}
    # Compare against both light and dark examples of each piece.
    def nearest(tile):
        def distance(example):
            return sum(abs(a - b) for a, b in zip(tile, example))

        return min(features, key=lambda label: min(map(distance, features[label])))

    return "".join(map(nearest, map(signature, current)))


def calibrate(tiles, labels):
    templates = {}
    seen = {}
    for index, (label, tile) in enumerate(zip(labels, tiles, strict=True)):
        name = f"{'abcdefgh'[index % 8]}{8 - index // 8}"
        other, origin = seen.setdefault(tile, (label, name))
        if other != label:
            raise ValueError(
                f"Calibration failed. {origin} and {name} look identical. "
                "Check screen recording permission and show the full starting "
                "position."
            )
        templates.setdefault(label, set()).add(tile)
    return templates

def starting_occupancy(tiles):
    """Require pieces on the outer ranks before learning piece names."""
    from statistics import median

    for i, tile in enumerate(tiles):
        green = tile[1::3]
        background = median(green[j] for j in (0, 1, 10, 11, 132, 133, 142, 143))
        contrast = sum(abs(green[12 * r + c] - background) > 38
                       for r in range(3, 10) for c in range(3, 9))
        if (contrast >= 9) != (i < 16 or i >= 48):
            return False
    return True
