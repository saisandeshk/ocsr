from collections.abc import Callable

System = Callable[[float, float], tuple[float, float]]
Matrix = tuple[tuple[float, float], tuple[float, float]]


def slopes(f: System, x: float, y: float) -> Matrix:
    """How fast both parts of f change with x and with y, at this point."""
    ...


def rest(f: System, x: float, y: float) -> tuple[float, float]:
    """The point near (x, y) at which f is (0, 0)."""
    ...


def verdict(f: System, x: float, y: float) -> str:
    """What a small push does at a point of rest: "stable", "unstable", "saddle",
    "stable spiral" or "unstable spiral"."""
    ...
