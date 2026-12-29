from collections.abc import Callable, Sequence

Table = list[list[int]]


def table_of(things: Sequence, op: Callable) -> Table:
    """The table of op, with each thing replaced by its place in the list."""
    ...


def flaw(table: Table) -> tuple | None:
    """None for a group, or a broken law: ("neutral",), ("inverse", a) or
    ("associative", a, b, c)."""
    ...


def orders(table: Table) -> list[int]:
    """How many equal factors give the neutral element, for each element."""
    ...
