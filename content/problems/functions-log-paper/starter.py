from math import exp, log


def line(us: list[float], vs: list[float]) -> tuple[float, float]:
    """Slope and intercept of the line with the smallest sum of squares."""
    ...


def power_law(xs: list[float], ys: list[float]) -> tuple[float, float]:
    """The numbers c and k of the law y = c * x**k."""
    ...


def growth(xs: list[float], ys: list[float]) -> tuple[float, float]:
    """The numbers c and b of the law y = c * b**x."""
    ...


def which(xs: list[float], ys: list[float]) -> str:
    """The law that fits better: "power law" or "growth"."""
    ...
