import math


def share_between(low: float, high: float, mean: float, sd: float) -> float:
    """The probability that a normal value lies between low and high."""
    a, b = ((limit - mean) / (sd * math.sqrt(2)) for limit in (low, high))
    if a < 0 < b:
        return (math.erf(b) - math.erf(a)) / 2
    near, far = sorted((abs(a), abs(b)))
    return (math.erfc(near) - math.erfc(far)) / 2


def exceeded_by(share: float, mean: float, sd: float) -> float:
    """The value that only this share of all normal values exceeds."""
    low, high = -10.0, 10.0
    for _ in range(60):
        middle = (low + high) / 2
        if share_between(middle, math.inf, 0, 1) > share:
            low = middle
        else:
            high = middle
    return mean + sd * low
