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
    for label, tile in zip(labels, tiles, strict=True):
        templates.setdefault(label, set()).add(tile)
    if recognize(templates, tiles) != labels:
        raise ValueError("Ambiguous starting board. Check crop and orientation.")
    return templates
