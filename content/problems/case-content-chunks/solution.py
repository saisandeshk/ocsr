import hashlib
from collections.abc import Callable, Iterable

import numpy as np


def cut(data: bytes, bits: int, smallest: int, largest: int) -> list[bytes]:
    """Cuts where the last 64 bytes have a rare property."""
    limit, mask = 2 ** (64 - bits), 2**64 - 1
    pieces, start, h = [], 0, 0
    for end, byte in enumerate(data, 1):
        h = (2 * h + GEAR[byte]) & mask
        length = end - start
        if h < limit and length >= smallest or length == largest:
            pieces.append(data[start:end])
            start, h = end, 0
    if start < len(data):
        pieces.append(data[start:])
    return pieces


def upload(
    store: dict[str, bytes], data: bytes, way: Callable[[bytes], list[bytes]]
) -> tuple[list[str], int]:
    """Stores a file. Returns the names of its pieces and how many bytes were new."""
    names, sent = [], 0
    for piece in way(data):
        name = name_of(piece)
        names.append(name)
        if name not in store:
            store[name] = piece
            sent += len(piece)
    return names, sent


def download(store: dict[str, bytes], names: Iterable[str]) -> bytes:
    """Puts a file together from its pieces."""
    return b"".join(store[name] for name in names)


# Ready to use:

_numbers = np.random.default_rng(2024).integers(0, 2**64, 256, dtype=np.uint64)
GEAR: list[int] = _numbers.tolist()


def name_of(piece: bytes) -> str:
    """The name of a piece, computed from its content."""
    return hashlib.sha256(piece).hexdigest()
