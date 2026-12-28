from collections import defaultdict


def busy(spans: list[tuple[str, float, float]]) -> dict[str, float]:
    """The sum of the durations of all spans of a name."""
    ...


def waited(spans: list[tuple[str, float, float]]) -> dict[str, float]:
    """How much of the time was spent waiting for each name, found from the end."""
    ...
