import math
from fractions import Fraction

Exact = int | Fraction


def heard(f: Exact, rate: Exact) -> Exact:
    """The lowest frequency with the same measurements as f."""
    rest = f % rate
    return min(rest, rate - rest)


def seen(turns: Exact, spokes: int, pictures: Exact) -> Exact:
    """The speed that one believes to see, negative for backward."""
    same = Fraction(pictures) / spokes
    rest = turns % same
    return rest if 2 * rest <= same else rest - same


def between(samples: list[float], t: float) -> float:
    """The value at the time t of the signal with these measurements."""
    n = len(samples)
    total = 0.0
    for place, x in enumerate(samples):
        turn = 2 * math.pi * (t - place) / n
        waves = sum(math.cos(k * turn) for k in range(1, n // 2 + 1))
        total += x * (1 + 2 * waves)
    return total / n
