from fractions import Fraction

Number = int | Fraction
Steps = list[tuple[Number, Number]]


def take_home(income: Number, steps: Steps) -> Number:
    """What is left of the income, if each rate applies from its start to the next."""
    ...


def income_for(net: Number, steps: Steps) -> Number:
    """The income of which net is left after the tax."""
    ...
