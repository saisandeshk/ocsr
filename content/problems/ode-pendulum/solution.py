from math import cos, pi, sin, sqrt

GRAVITY = 9.81


def period(length: float, angle: float) -> float:
    """The exact time for one swing to and fro, let go at this angle (in radians)."""
    a, b = 1.0, cos(angle / 2)
    while abs(a - b) > 1e-15 * a:
        a, b = (a + b) / 2, sqrt(a * b)
    return 2 * pi * sqrt(length / GRAVITY) / a


def _step(q: float, theta: float, omega: float, h: float) -> tuple[float, float]:
    k1, l1 = omega, -q * sin(theta)
    k2, l2 = omega + h / 2 * l1, -q * sin(theta + h / 2 * k1)
    k3, l3 = omega + h / 2 * l2, -q * sin(theta + h / 2 * k2)
    k4, l4 = omega + h * l3, -q * sin(theta + h * k3)
    return (theta + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4),
            omega + h / 6 * (l1 + 2 * l2 + 2 * l3 + l4))


def measured_period(length: float, angle: float) -> float:
    """The same time, measured while the pendulum swings in small steps."""
    q = GRAVITY / length
    h, time, theta, omega = 0.002 / sqrt(q), 0.0, angle, 0.0
    while theta > 0:
        before = theta, omega
        theta, omega = _step(q, theta, omega, h)
        time += h
    low, high = 0.0, h
    for _ in range(50):
        middle = (low + high) / 2
        if _step(q, *before, middle)[0] > 0:
            low = middle
        else:
            high = middle
    return 4 * (time - h + low)


def seconds_lost(angle: float) -> float:
    """By how many seconds a clock for tiny swings is slow after a day."""
    ratio = period(1, angle) / (2 * pi * sqrt(1 / GRAVITY))
    return 86_400 * (1 - 1 / ratio)
