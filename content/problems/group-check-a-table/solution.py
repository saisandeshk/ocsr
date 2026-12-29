from collections.abc import Callable, Sequence
from itertools import product

Table = list[list[int]]


def table_of(things: Sequence, op: Callable) -> Table:
    """The table of op, with each thing replaced by its place in the list."""
    things = list(things)
    return [[things.index(op(x, y)) for y in things] for x in things]


def _neutral(table: Table) -> int | None:
    every = range(len(table))
    for e in every:
        if all(table[e][a] == a == table[a][e] for a in every):
            return e
    return None


def flaw(table: Table) -> tuple | None:
    """None for a group, or a broken law: ("neutral",), ("inverse", a) or
    ("associative", a, b, c)."""
    every = range(len(table))
    e = _neutral(table)
    if e is None:
        return ("neutral",)
    for a in every:
        if not any(table[a][b] == e == table[b][a] for b in every):
            return "inverse", a
    for a, b, c in product(every, repeat=3):
        if table[table[a][b]][c] != table[a][table[b][c]]:
            return "associative", a, b, c
    return None


def orders(table: Table) -> list[int]:
    """How many equal factors give the neutral element, for each element."""
    e, result = _neutral(table), []
    for a in range(len(table)):
        power, count = a, 1
        while power != e:
            power = table[power][a]
            count += 1
        result.append(count)
    return result
