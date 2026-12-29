import math

Wave = tuple[float, float]


def combine(waves: list[Wave]) -> Wave:
    """Height and start of the sum of waves a * sin(x + start), given as (a, start)."""
    u = sum(a * math.cos(start) for a, start in waves)
    v = sum(a * math.sin(start) for a, start in waves)
    return math.hypot(u, v), math.atan2(v, u)


def leftover(frequency: float, delay: float) -> float:
    """The height of what is left when a tone meets its opposite, which is late."""
    return 2 * abs(math.sin(math.pi * frequency * delay))


def helps_below(delay: float) -> float:
    """The frequency up to which the opposite makes a tone quieter."""
    return 1 / (6 * delay)
