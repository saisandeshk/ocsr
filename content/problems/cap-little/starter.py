from collections import Counter


def in_progress(log: list[tuple[float, float]]) -> tuple[float, int]:
    """The mean and the largest number of requests in progress."""
    ...


def pool_size(log: list[tuple[float, float]], share: float) -> int:
    """The smallest number that is exceeded for at most this share of the time."""
    ...
