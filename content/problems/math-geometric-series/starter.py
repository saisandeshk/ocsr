def level_after(dose: float, kept: float, days: int) -> float:
    """dose + dose * kept + dose * kept**2 + ...,
    with as many terms as there are days."""
    ...


def highest_level(dose: float, kept: float) -> float:
    """The sum of infinitely many terms. A ValueError if there is none."""
    ...


def days_until(kept: float, share: float) -> int:
    """The first day on which the level is at least this share of the highest one."""
    ...
