from fractions import Fraction

Exact = int | Fraction


def heard(f: Exact, rate: Exact) -> Exact:
    """The lowest frequency with the same measurements as f."""
    ...


def seen(turns: Exact, spokes: int, pictures: Exact) -> Exact:
    """The speed that one believes to see, negative for backward."""
    ...


def between(samples: list[float], t: float) -> float:
    """The value at the time t of the signal with these measurements."""
    ...
