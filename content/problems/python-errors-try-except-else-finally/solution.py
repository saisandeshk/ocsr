import os
from collections.abc import Iterable
from pathlib import Path


def write_safely(path: Path, pieces: Iterable[str]) -> int:
    """Puts these pieces into the file, all of them or none.

    Returns the number of characters.
    """
    neighbor = path.with_name(path.name + ".tmp")
    try:
        with open(neighbor, "w", encoding="utf-8", newline="") as file:
            count = sum(file.write(piece) for piece in pieces)
        os.replace(neighbor, path)
    except BaseException:  # a Ctrl+C as well: tidy up, and let it go on
        neighbor.unlink(missing_ok=True)
        raise
    return count
