from collections.abc import Iterable, Iterator


def records(lines: Iterable[str]) -> Iterator[tuple[str, str, str]]:
    """Hands out (level, module, message) for each good line,
    and passes over the others."""
    ...


def top_errors(lines: Iterable[str], n: int) -> list[tuple[str, int]]:
    """The n modules with the most lines of the level ERROR, with their counts,
    the most frequent first."""
    ...
