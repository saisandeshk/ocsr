Formula = tuple

OPPOSITE = {"and": "or", "or": "and", "all": "some", "some": "all"}


def holds(formula: Formula, things: list, facts: dict[str, set[tuple]]) -> bool:
    """Whether the formula is true in a world with these things and facts."""
    ...


def negate(formula: Formula) -> Formula:
    """The opposite of the formula, with "not" only directly before facts."""
    ...
