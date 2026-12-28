from collections.abc import Iterable


def total_length(lines: Iterable[str]) -> int:
    """The number of characters of all lines together."""
    return sum(len(line) for line in lines)


def has_long_line(lines: Iterable[str], limit: int) -> bool:
    """Whether a line has more than limit characters.

    Reads no further than the first one.
    """
    return any(len(line) > limit for line in lines)


def first_with(lines: Iterable[str], word: str) -> str | None:
    """The first line that contains the word, or None.

    Reads no further than it has to.
    """
    return next((line for line in lines if word in line), None)
