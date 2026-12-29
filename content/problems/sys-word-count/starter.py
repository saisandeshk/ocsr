from typing import NamedTuple


def describe(data: bytes) -> "Piece":
    """The lines, words and bytes, and whether a word touches the left and right end."""
    ...


def join(a: "Piece", b: "Piece") -> "Piece":
    """The description of the bytes of a, followed by those of b."""
    ...


def wc(pieces: list[bytes]) -> tuple[int, int, int]:
    """The lines, words and bytes of all pieces together, as one text."""
    ...


# Ready to use:


class Piece(NamedTuple):
    """What one has to know about some bytes to count on from there."""

    lines: int
    words: int
    size: int
    starts_word: bool
    ends_word: bool


SPACE = b" \t\n\v\f\r"
