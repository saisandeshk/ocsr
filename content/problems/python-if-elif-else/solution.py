Brackets = list[tuple[float, float]]


def rate_at(income: float, brackets: Brackets) -> float:
    """The rate of the highest bracket (above, rate) that the income has reached."""
    for above, rate in reversed(brackets):
        if income > above:
            return rate
    return brackets[0][1]


def cliff_tax(income: float, brackets: Brackets) -> float:
    """The tax if the highest rate that is reached holds for the whole income."""
    return income * rate_at(income, brackets)


def tax(income: float, brackets: Brackets) -> float:
    """The tax if each rate holds only for what lies in its bracket."""
    ends = [above for above, _ in brackets[1:]] + [float("inf")]
    return sum(
        rate * max(min(income, end) - above, 0)
        for (above, rate), end in zip(brackets, ends)
    )
