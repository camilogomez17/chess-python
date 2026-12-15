"""Store sampled squares locally, never the desktop or full capture."""

import json
from pathlib import Path

FILE = Path(__file__).with_name(".piece-samples.json")


def save(templates):
    data = {key: [tile.hex() for tile in tiles] for key, tiles in templates.items()}
    try:
        FILE.write_text(json.dumps(data), encoding="utf8")
    except OSError:
        print("Cannot save calibration. Using this session only.", flush=True)


def load():
    try:
        data = json.loads(FILE.read_text(encoding="utf8"))
        if not isinstance(data, dict) or set(data) != set(".KQRBNPkqrbnp"):
            return None
        samples = {k: {bytes.fromhex(t) for t in group} for k, group in data.items()}
        if all(
            group and all(len(t) == 432 for t in group) for group in samples.values()
        ):
            return samples
    except (OSError, ValueError, TypeError):
        pass
    return None
