from collections.abc import Callable

System = Callable[[float, float], tuple[float, float]]
Matrix = tuple[tuple[float, float], tuple[float, float]]


def slopes(f: System, x: float, y: float) -> Matrix:
    """How fast both parts of f change with x and with y, at this point."""
    h = 1e-5
    right, left = f(x + h, y), f(x - h, y)
    up, down = f(x, y + h), f(x, y - h)
    a, c = [(p - q) / (2 * h) for p, q in zip(right, left)]
    b, d = [(p - q) / (2 * h) for p, q in zip(up, down)]
    return (a, b), (c, d)


def rest(f: System, x: float, y: float) -> tuple[float, float]:
    """The point near (x, y) at which f is (0, 0)."""
    for _ in range(10):
        (a, b), (c, d) = slopes(f, x, y)
        p, q = f(x, y)
        determinant = a * d - b * c
        x -= (d * p - b * q) / determinant
        y -= (a * q - c * p) / determinant
    return x, y


def verdict(f: System, x: float, y: float) -> str:
    """What a small push does at a point of rest: "stable", "unstable", "saddle",
    "stable spiral" or "unstable spiral"."""
    (a, b), (c, d) = slopes(f, x, y)
    trace, determinant = a + d, a * d - b * c
    if determinant < 0:
        return "saddle"
    word = "stable" if trace < 0 else "unstable"
    return word + " spiral" if trace * trace < 4 * determinant else word
