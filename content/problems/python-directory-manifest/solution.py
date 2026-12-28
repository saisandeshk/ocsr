import hashlib
from pathlib import Path


def manifest(folder: Path) -> dict[str, str]:
    """The SHA-256 of every file below the folder, by its path relative to the folder,
    with / between the parts."""
    return {
        path.relative_to(folder).as_posix(): hashlib.sha256(
            path.read_bytes()
        ).hexdigest()
        for path in folder.rglob("*")
        if path.is_file()
    }


def fingerprint(files: dict[str, str]) -> str:
    """The SHA-256 of the lines "<hash>  <path>", in the order of the paths,
    each with a line break at its end."""
    lines = (f"{digest}  {path}\n" for path, digest in sorted(files.items()))
    return hashlib.sha256("".join(lines).encode()).hexdigest()
