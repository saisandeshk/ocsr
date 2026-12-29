from fractions import Fraction

Number = int | Fraction
Steps = list[tuple[Number, Number]]


def take_home(income: Number, steps: Steps) -> Number:
    """What is left of the income, if each rate applies from its start to the next."""
    left = income
    ends = [start for start, _ in steps[1:]] + [income]
    for (start, rate), end in zip(steps, ends):
        left -= rate * max(0, min(income, end) - start)
    return left


def income_for(net: Number, steps: Steps) -> Number:
    """The income of which net is left after the tax."""
    for (start, rate), (end, _) in zip(steps, steps[1:]):
        full = (1 - rate) * (end - start)
        if net <= full:
            break
        net -= full
    else:
        start, rate = steps[-1]
    return start + Fraction(net) / (1 - rate)
