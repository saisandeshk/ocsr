import math


def share_between(low: float, high: float, mean: float, sd: float) -> float:
    """The probability that a normal value lies between low and high."""
    ...


def exceeded_by(share: float, mean: float, sd: float) -> float:
    """The value that only this share of all normal values exceeds."""
    ...
