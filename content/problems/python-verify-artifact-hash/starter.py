import hashlib
from collections.abc import Iterable
from pathlib import Path


def save_checked(chunks: Iterable[bytes], target: Path, sha256: str) -> None:
    """Writes the pieces to target, but only if their SHA-256 is the expected one.

    ValueError if not.
    """
    ...
