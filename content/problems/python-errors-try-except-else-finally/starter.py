from collections.abc import Iterable
from pathlib import Path


def write_safely(path: Path, pieces: Iterable[str]) -> int:
    """Puts these pieces into the file, all of them or none.

    Returns the number of characters.
    """
    ...
