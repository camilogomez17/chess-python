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


def recognize(templates, current):
    # Compare against both light and dark examples of each piece.
    def nearest(tile):
        def distance(example):
            return sum(abs(a - b) for a, b in zip(tile, example))

        return min(templates, key=lambda label: min(map(distance, templates[label])))

    return "".join(map(nearest, current))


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
                "position. Run python main.py --manual to select just the 64 squares."
            )
        templates.setdefault(label, set()).add(tile)
    return templates
