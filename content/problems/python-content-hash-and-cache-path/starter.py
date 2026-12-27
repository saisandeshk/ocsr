import hashlib
from pathlib import Path


class Store:
    """Contents in a folder, each under its own SHA-256: root/<2 digits>/<62 digits>."""

    def __init__(self, root: Path):
        ...

    def put(self, data: bytes) -> str:
        """Stores the content once, and returns its digest."""
        ...

    def get(self, digest: str) -> bytes:
        """The content. KeyError if there is none, ValueError if it is damaged."""
        ...

    def __contains__(self, digest: str) -> bool:
        """Whether the content with this digest is there."""
        ...
