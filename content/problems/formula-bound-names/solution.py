Formula = int | str | tuple


def value(formula: Formula, known: dict[str, int]) -> int:
    """The number that the formula stands for, if the names have these values."""
    if isinstance(formula, int):
        return formula
    if isinstance(formula, str):
        return known[formula]
    if formula[0] == "sum":
        _, i, low, high, body = formula
        counts = range(value(low, known), value(high, known) + 1)
        return sum(value(body, {**known, i: k}) for k in counts)
    kind, a, b = formula
    x, y = value(a, known), value(b, known)
    return x + y if kind == "+" else x * y


def free(formula: Formula) -> set[str]:
    """The names whose value has to come from outside."""
    if isinstance(formula, int):
        return set()
    if isinstance(formula, str):
        return {formula}
    if formula[0] == "sum":
        _, i, low, high, body = formula
        return free(low) | free(high) | (free(body) - {i})
    return free(formula[1]) | free(formula[2])
