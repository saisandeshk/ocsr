from math import exp, log


def line(us: list[float], vs: list[float]) -> tuple[float, float]:
    """Slope and intercept of the line with the smallest sum of squares."""
    u0, v0 = sum(us) / len(us), sum(vs) / len(vs)
    slope = sum((u - u0) * (v - v0) for u, v in zip(us, vs))
    slope /= sum((u - u0) ** 2 for u in us)
    return slope, v0 - slope * u0


def power_law(xs: list[float], ys: list[float]) -> tuple[float, float]:
    """The numbers c and k of the law y = c * x**k."""
    k, d = line([log(x) for x in xs], [log(y) for y in ys])
    return exp(d), k


def growth(xs: list[float], ys: list[float]) -> tuple[float, float]:
    """The numbers c and b of the law y = c * b**x."""
    slope, d = line(xs, [log(y) for y in ys])
    return exp(d), exp(slope)


def which(xs: list[float], ys: list[float]) -> str:
    """The law that fits better: "power law" or "growth"."""

    def misfit(us: list[float], vs: list[float]) -> float:
        slope, d = line(us, vs)
        return sum((v - slope * u - d) ** 2 for u, v in zip(us, vs))

    logs = [log(y) for y in ys]
    if min(xs) <= 0 or misfit(xs, logs) < misfit([log(x) for x in xs], logs):
        return "growth"
    return "power law"
