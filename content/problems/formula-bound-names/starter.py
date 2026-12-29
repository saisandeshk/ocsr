Formula = int | str | tuple


def value(formula: Formula, known: dict[str, int]) -> int:
    """The number that the formula stands for, if the names have these values."""
    ...


def free(formula: Formula) -> set[str]:
    """The names whose value has to come from outside."""
    ...
