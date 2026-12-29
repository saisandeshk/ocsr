from math import cos, pi, sin, sqrt

GRAVITY = 9.81


def period(length: float, angle: float) -> float:
    """The exact time for one swing to and fro, let go at this angle (in radians)."""
    ...


def measured_period(length: float, angle: float) -> float:
    """The same time, measured while the pendulum swings in small steps."""
    ...


def seconds_lost(angle: float) -> float:
    """By how many seconds a clock for tiny swings is slow after a day."""
    ...
