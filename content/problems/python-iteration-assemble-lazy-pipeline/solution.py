from collections import Counter
from collections.abc import Iterable, Iterator


def records(lines: Iterable[str]) -> Iterator[tuple[str, str, str]]:
    """Hands out (level, module, message) for each good line,
    and passes over the others."""
    for line in lines:
        parts = line.strip().split(None, 2)
        if len(parts) == 3:
            yield tuple(parts)


def top_errors(lines: Iterable[str], n: int) -> list[tuple[str, int]]:
    """The n modules with the most lines of the level ERROR, with their counts,
    the most frequent first."""
    counts = Counter(module for level, module, _ in records(lines) if level == "ERROR")
    return sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))[:n]
