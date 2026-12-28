Brackets = list[tuple[float, float]]


def rate_at(income: float, brackets: Brackets) -> float:
    """The rate of the highest bracket (above, rate) that the income has reached."""
    ...


def cliff_tax(income: float, brackets: Brackets) -> float:
    """The tax if the highest rate that is reached holds for the whole income."""
    ...


def tax(income: float, brackets: Brackets) -> float:
    """The tax if each rate holds only for what lies in its bracket."""
    ...
