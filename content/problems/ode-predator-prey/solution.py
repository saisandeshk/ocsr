from math import atan2, log, pi, remainder

Rates = tuple[float, float, float, float]


def level(x: float, y: float, rates: Rates) -> float:
    """The quantity that stays the same along every solution."""
    a, b, c, d = rates
    return c * x - d * log(x) + b * y - a * log(y)


def _step(x: float, y: float, rates: Rates, h: float) -> tuple[float, float]:
    a, b, c, d = rates

    def f(x: float, y: float) -> tuple[float, float]:
        return x * (a - b * y), y * (c * x - d)

    p1, q1 = f(x, y)
    p2, q2 = f(x + h / 2 * p1, y + h / 2 * q1)
    p3, q3 = f(x + h / 2 * p2, y + h / 2 * q2)
    p4, q4 = f(x + h * p3, y + h * q3)
    return (x + h / 6 * (p1 + 2 * p2 + 2 * p3 + p4),
            y + h / 6 * (q1 + 2 * q2 + 2 * q3 + q4))


def once_around(x: float, y: float, rates: Rates) -> tuple[float, float, float]:
    """The time for one loop from (x, y), and the means of x and y over it."""
    a, b, c, d = rates

    def direction(x: float, y: float) -> float:
        return atan2(log(y * b / a), log(x * c / d))

    h, time, turned, sum_x, sum_y = 0.001, 0.0, 0.0, 0.0, 0.0
    while turned < 2 * pi:
        new_x, new_y = _step(x, y, rates, h)
        turn = remainder(direction(new_x, new_y) - direction(x, y), 2 * pi)
        part = min(1.0, (2 * pi - turned) / turn)
        time += part * h
        sum_x += part * h * (x + part * (new_x - x) / 2)
        sum_y += part * h * (y + part * (new_y - y) / 2)
        turned += turn
        x, y = new_x, new_y
    return time, sum_x / time, sum_y / time
