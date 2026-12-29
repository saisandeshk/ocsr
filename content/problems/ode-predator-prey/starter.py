from math import atan2, log, pi, remainder

Rates = tuple[float, float, float, float]


def level(x: float, y: float, rates: Rates) -> float:
    """The quantity that stays the same along every solution."""
    ...


def once_around(x: float, y: float, rates: Rates) -> tuple[float, float, float]:
    """The time for one loop from (x, y), and the means of x and y over it."""
    ...
