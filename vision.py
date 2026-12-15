"""Learn square appearances from a standard starting position."""


def sample_square(frame, index, flipped=False, dx=0, dy=0):
    row, col = divmod(63 - index if flipped else index, 8)
    pixels = []
    for y in range(2, 14):
        for x in range(2, 14):
            point = (
                int((col + x / 16) * frame.width / 8) + dx,
                int((row + y / 16) * frame.height / 8) + dy,
            )
            pixels.extend(frame.pixel(*point))
    return bytes(pixels)


def samples(frame, flipped=False):
    return [sample_square(frame, i, flipped) for i in range(64)]


def retry_unclear(frame, flipped, templates, observed):
    """Sample nearby alignments only for isolated uncertain squares."""
    if not 1 <= observed.count("?") <= 3:
        return observed
    result = list(observed)
    step = max(1, round(min(frame.width, frame.height) / 512))
    for i, label in enumerate(observed):
        if label != "?":
            continue
        variants = [
            sample_square(frame, i, flipped, x, y)
            for x in (-step, 0, step)
            for y in (-step, 0, step)
            if x or y
        ]
        votes = recognize(templates, variants)
        for piece in set(votes) - {"?"}:
            if votes.count(piece) >= 5:
                result[i] = piece
                break
    return "".join(result)


def signature(tile):
    """Reduce the effect of a piece changing background squares."""
    if len(tile) != 432:
        return tile
    from statistics import median

    corners = (0, 1, 10, 11, 132, 133, 142, 143)
    bg = [median(tile[3 * j + channel] for j in corners) for channel in range(3)]
    return bytes(
        tile[i + 1] if any(abs(tile[i + k] - bg[k]) >= 34 for k in range(3)) else 128
        for i in range(0, len(tile), 3)
    )


def recognize(templates, current):
    features = {k: {signature(t) for t in group} for k, group in templates.items()}

    # Compare against both light and dark examples of each piece.
    def nearest(tile):
        def distance(example):
            return sum(abs(a - b) for a, b in zip(tile, example))

        scores = sorted(
            (min(map(distance, group)), label) for label, group in features.items()
        )
        best, label = scores[0]
        # Reject a poor match or near tie instead of guessing a legal-looking piece.
        if best > 32 * len(tile) or (len(scores) > 1 and scores[1][0] <= best * 1.06):
            return "?"
        return label

    return "".join(map(nearest, map(signature, current)))


def calibrate(tiles, labels):
    templates = {}
    seen = {}
    for index, (label, tile) in enumerate(zip(labels, tiles, strict=True)):
        name = f"{'abcdefgh'[index % 8]}{8 - index // 8}"
        other, origin = seen.setdefault(signature(tile), (label, name))
        if other != label:
            raise ValueError(
                f"Calibration failed. {origin} and {name} look identical. "
                "Check screen recording permission and show the full starting "
                "position."
            )
        templates.setdefault(label, set()).add(tile)
    return templates


def starting_mismatches(tiles):
    """Compare all color channels so pale pieces stand out on pale wood."""
    from statistics import median

    mismatches = []
    for i, tile in enumerate(tiles):
        corners = (0, 1, 10, 11, 132, 133, 142, 143)
        bg = [median(tile[3 * j + channel] for j in corners) for channel in range(3)]
        occupied = 0
        for row in range(3, 10):
            for col in range(3, 9):
                offset = 3 * (12 * row + col)
                if any(abs(tile[offset + k] - bg[k]) > 38 for k in range(3)):
                    occupied += 1
        if (occupied >= 9) != (i < 16 or i >= 48):
            mismatches.append(f"{'abcdefgh'[i % 8]}{8 - i // 8}")
    return mismatches


def starting_occupancy(tiles):
    return not starting_mismatches(tiles)
