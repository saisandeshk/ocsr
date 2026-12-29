from itertools import product

Formula = str | tuple


def column(formula: Formula, names: list[str]) -> list[bool]:
    """The last column of the truth table, from "all are true" to "all are false"."""
    ...


def from_column(column: list[bool], names: list[str]) -> Formula:
    """A formula of "not", "and" and "or" whose truth table has this last column."""
    ...


def only_nand(formula: Formula) -> Formula:
    """A formula with the same truth table that uses no other word than "nand"."""
    ...
