import math


def level_after(dose: float, kept: float, days: int) -> float:
    """dose + dose * kept + dose * kept**2 + ...,
    with as many terms as there are days."""
    if kept == 1:
        return dose * days
    return dose * (1 - kept**days) / (1 - kept)


def highest_level(dose: float, kept: float) -> float:
    """The sum of infinitely many terms. A ValueError if there is none."""
    if kept >= 1:
        raise ValueError("the level grows without end")
    return dose / (1 - kept)


def days_until(kept: float, share: float) -> int:
    """The first day on which the level is at least this share of the highest one."""
    if kept == 0:
        return 1
    return max(1, math.ceil(math.log(1 - share + 1e-9) / math.log(kept)))
