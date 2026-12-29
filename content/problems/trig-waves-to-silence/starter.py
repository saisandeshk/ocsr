import math

Wave = tuple[float, float]


def combine(waves: list[Wave]) -> Wave:
    """Height and start of the sum of waves a * sin(x + start), given as (a, start)."""
    ...


def leftover(frequency: float, delay: float) -> float:
    """The height of what is left when a tone meets its opposite, which is late."""
    ...


def helps_below(delay: float) -> float:
    """The frequency up to which the opposite makes a tone quieter."""
    ...
