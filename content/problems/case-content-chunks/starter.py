import hashlib
from collections.abc import Callable, Iterable

import numpy as np


def cut(data: bytes, bits: int, smallest: int, largest: int) -> list[bytes]:
    """Cuts where the last 64 bytes have a rare property."""
    ...


def upload(
    store: dict[str, bytes], data: bytes, way: Callable[[bytes], list[bytes]]
) -> tuple[list[str], int]:
    """Stores a file. Returns the names of its pieces and how many bytes were new."""
    ...


def download(store: dict[str, bytes], names: Iterable[str]) -> bytes:
    """Puts a file together from its pieces."""
    ...


# Ready to use:

_numbers = np.random.default_rng(2024).integers(0, 2**64, 256, dtype=np.uint64)
GEAR: list[int] = _numbers.tolist()


def name_of(piece: bytes) -> str:
    """The name of a piece, computed from its content."""
    return hashlib.sha256(piece).hexdigest()
