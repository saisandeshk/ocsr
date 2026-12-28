import hashlib
from collections import defaultdict
from collections.abc import Iterable, Sequence
from itertools import combinations


def shingles(text: str, n: int) -> set[tuple[str, ...]]:
    """All pieces of n words in a row. A shorter text is one piece by itself."""
    words = text.split()
    if not words:
        return set()
    return {tuple(words[i : i + n]) for i in range(max(1, len(words) - n + 1))}


def signature(pieces: set[tuple[str, ...]], seeds: Iterable[int]) -> list[int]:
    """The smallest number of any piece, for each seed."""
    return [min(number(piece, seed) for piece in pieces) for seed in seeds]


def candidates(signatures: Sequence[Sequence[int]], bands: int) -> set[tuple[int, int]]:
    """All pairs of pages that agree in every number of at least one band."""
    pairs = set()
    rows = len(signatures[0]) // bands if signatures else 0
    for start in range(0, rows * bands, rows or 1):
        drawers = defaultdict(list)
        for page, numbers in enumerate(signatures):
            drawers[tuple(numbers[start : start + rows])].append(page)
        for pages in drawers.values():
            pairs.update(combinations(pages, 2))
    return pairs


def number(piece: tuple[str, ...], seed: int) -> int:
    text = f"{seed} {' '.join(piece)}".encode()
    return int.from_bytes(hashlib.blake2b(text, digest_size=8).digest())
