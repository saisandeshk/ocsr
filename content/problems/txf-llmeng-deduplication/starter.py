import hashlib
from collections import defaultdict
from collections.abc import Iterable, Sequence
from itertools import combinations


def shingles(text: str, n: int) -> set[tuple[str, ...]]:
    """All pieces of n words in a row. A shorter text is one piece by itself."""
    ...


def signature(pieces: set[tuple[str, ...]], seeds: Iterable[int]) -> list[int]:
    """The smallest number of any piece, for each seed."""
    ...


def candidates(signatures: Sequence[Sequence[int]], bands: int) -> set[tuple[int, int]]:
    """All pairs of pages that agree in every number of at least one band."""
    ...


# Ready to use:


def number(piece: tuple[str, ...], seed: int) -> int:
    text = f"{seed} {' '.join(piece)}".encode()
    return int.from_bytes(hashlib.blake2b(text, digest_size=8).digest())
