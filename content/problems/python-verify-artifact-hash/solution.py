import hashlib
from collections.abc import Iterable
from pathlib import Path


def save_checked(chunks: Iterable[bytes], target: Path, sha256: str) -> None:
    """Writes the pieces to target, but only if their SHA-256 is the expected one.

    ValueError if not.
    """
    part = target.with_name(target.name + ".part")
    seen = hashlib.sha256()
    try:
        with open(part, "wb") as f:
            for piece in chunks:
                f.write(piece)
                seen.update(piece)
        if seen.hexdigest() != sha256.lower():
            raise ValueError(
                f"{target.name}: expected {sha256}, got {seen.hexdigest()}"
            )
        part.replace(target)
    except BaseException:
        part.unlink(missing_ok=True)
        raise
