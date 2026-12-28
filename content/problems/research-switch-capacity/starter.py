import math


def seats(words: int, experts: int, factor: float) -> int:
    """The even share of the words for each expert, times the factor, rounded up."""
    ...


def lost_share(words: int, experts: int, factor: float) -> float:
    """The share of words without a seat, on average,
    if each goes to any expert with the same probability."""
    ...


def factor_for(words: int, experts: int, limit: float) -> float:
    """The smallest factor from 1.00, 1.01, 1.02,
    ... with which at most this share is lost."""
    ...
