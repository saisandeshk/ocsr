from collections.abc import Iterable


def run(table: Iterable, steps: list[tuple]) -> tuple[list, list[int]]:
    """The rows that come out of the last step,
    and how many rows the table and each step have handed on.

    A step is ("filter", test), ("sort", key) or ("limit", n).
    """
    ...
