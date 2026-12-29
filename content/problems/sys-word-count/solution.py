from functools import reduce
from typing import NamedTuple


class Piece(NamedTuple):
    """What one has to know about some bytes to count on from there."""

    lines: int
    words: int
    size: int
    starts_word: bool
    ends_word: bool


SPACE = b" \t\n\v\f\r"


def describe(data: bytes) -> Piece:
    """The lines, words and bytes, and whether a word touches the left and right end."""
    words, inside = 0, False
    for byte in data:
        before, inside = inside, byte not in SPACE
        words += inside and not before
    starts = bool(data) and data[0] not in SPACE
    return Piece(data.count(b"\n"), words, len(data), starts, inside)


def join(a: Piece, b: Piece) -> Piece:
    """The description of the bytes of a, followed by those of b."""
    if not a.size or not b.size:
        return a if a.size else b
    cut = a.ends_word and b.starts_word
    return Piece(
        a.lines + b.lines,
        a.words + b.words - cut,
        a.size + b.size,
        a.starts_word,
        b.ends_word,
    )


def wc(pieces: list[bytes]) -> tuple[int, int, int]:
    """The lines, words and bytes of all pieces together, as one text."""
    return reduce(join, map(describe, pieces), describe(b""))[:3]
