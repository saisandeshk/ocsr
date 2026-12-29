from math import exp, log


def cool(start: float, room: float, rate: float, minutes: float) -> float:
    """The temperature after so many minutes, if T' = -rate * (T - room)."""
    ...


def cooling_rate(start: float, end: float, room: float, minutes: float) -> float:
    """The rate with which something gets from start to end in this time."""
    ...


def minutes_until(start: float, goal: float, room: float, rate: float) -> float:
    """How long it takes until the temperature is goal."""
    ...


def milk(
    coffee: float, milk: float, share: float, room: float, rate: float, minutes: float
) -> tuple[float, float]:
    """The final temperatures with the milk added now, and with the milk added later."""
    ...
