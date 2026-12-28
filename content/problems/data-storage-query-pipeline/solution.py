from collections.abc import Iterable
from itertools import islice


def run(table: Iterable, steps: list[tuple]) -> tuple[list, list[int]]:
    """The rows that come out of the last step,
    and how many rows the table and each step have handed on.

    A step is ("filter", test), ("sort", key) or ("limit", n).
    """
    counts = [0] * (len(steps) + 1)

    def counted(rows, place):
        for row in rows:
            counts[place] += 1
            yield row

    def in_order(rows, key):
        yield from sorted(rows, key=key)

    rows = counted(table, 0)
    for place, (kind, argument) in enumerate(steps, 1):
        match kind:
            case "filter":
                rows = filter(argument, rows)
            case "sort":
                rows = in_order(rows, argument)
            case "limit":
                rows = islice(rows, argument)
        rows = counted(rows, place)
    return list(rows), counts
