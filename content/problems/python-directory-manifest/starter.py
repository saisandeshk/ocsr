import hashlib
from pathlib import Path


def manifest(folder: Path) -> dict[str, str]:
    """The SHA-256 of every file below the folder, by its path relative to the folder,
    with / between the parts."""
    ...


def fingerprint(files: dict[str, str]) -> str:
    """The SHA-256 of the lines "<hash>  <path>", in the order of the paths,
    each with a line break at its end."""
    ...
