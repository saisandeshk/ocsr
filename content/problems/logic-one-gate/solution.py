from itertools import product

Formula = str | tuple


def column(formula: Formula, names: list[str]) -> list[bool]:
    """The last column of the truth table, from "all are true" to "all are false"."""

    def true(f, row):
        if isinstance(f, str):
            return row[f]
        kind, *parts = f
        a, b = true(parts[0], row), true(parts[-1], row)
        return {
            "not": not a,
            "and": a and b,
            "or": a or b,
            "if": not a or b,
            "nand": not (a and b),
        }[kind]

    rows = product((True, False), repeat=len(names))
    return [true(formula, dict(zip(names, row))) for row in rows]


def from_column(column: list[bool], names: list[str]) -> Formula:
    """A formula of "not", "and" and "or" whose truth table has this last column."""
    whole = None
    for row, wanted in zip(product((True, False), repeat=len(names)), column):
        if wanted:
            here = None
            for name, value in zip(names, row):
                part = name if value else ("not", name)
                here = ("and", here, part) if here else part
            whole = ("or", whole, here) if whole else here
    return whole or ("and", names[0], ("not", names[0]))


def only_nand(formula: Formula) -> Formula:
    """A formula with the same truth table that uses no other word than "nand"."""
    if isinstance(formula, str):
        return formula
    kind, *parts = formula
    a, b = only_nand(parts[0]), only_nand(parts[-1])
    if kind == "not":
        return ("nand", a, a)
    if kind == "and":
        return ("nand", ("nand", a, b), ("nand", a, b))
    if kind == "or":
        return ("nand", ("nand", a, a), ("nand", b, b))
    return ("nand", a, ("nand", b, b)) if kind == "if" else ("nand", a, b)
