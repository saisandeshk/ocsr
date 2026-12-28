import hashlib
import re
from pathlib import Path


class Store:
    """Contents in a folder, each under its own SHA-256: root/<2 digits>/<62 digits>."""

    def __init__(self, root: Path):
        self.root = root

    def path(self, digest: str) -> Path:
        if not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise KeyError(digest)
        return self.root / digest[:2] / digest[2:]

    def put(self, data: bytes) -> str:
        """Stores the content once, and returns its digest."""
        digest = hashlib.sha256(data).hexdigest()
        path = self.path(digest)
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        return digest

    def get(self, digest: str) -> bytes:
        """The content. KeyError if there is none, ValueError if it is damaged."""
        if digest not in self:
            raise KeyError(digest)
        data = self.path(digest).read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"the content of {digest} is damaged")
        return data

    def __contains__(self, digest: str) -> bool:
        """Whether the content with this digest is there."""
        return (
            re.fullmatch(r"[0-9a-f]{64}", digest) is not None
            and self.path(digest).is_file()
        )
