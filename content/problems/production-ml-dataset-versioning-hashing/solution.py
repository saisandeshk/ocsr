import hashlib
import json
from collections.abc import Iterable

SIZE = 2**256


def row_hash(row: dict) -> int:
    """The SHA-256 of the row as JSON with sorted keys, as an integer."""
    text = json.dumps(row, sort_keys=True)
    return int.from_bytes(hashlib.sha256(text.encode()).digest(), "big")


def fingerprint(rows: Iterable[dict], start: int = 0) -> int:
    """start and the hashes of all rows, added up modulo 2**256."""
    return (start + sum(row_hash(row) for row in rows)) % SIZE


def without(number: int, rows: Iterable[dict]) -> int:
    """The fingerprint that is left when these rows are taken away."""
    return (number - fingerprint(rows)) % SIZE
