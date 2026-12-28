from typing import Any


def sort_by(rows: list[dict[str, Any]], *columns: str) -> list[dict[str, Any]]:
    """The rows sorted by these columns, the most important one first.

    "-name" goes from the largest to the smallest.
    """
    result = list(rows)
    for column in reversed(columns):
        name, down = column.removeprefix("-"), column.startswith("-")
        # A sort that goes backward turns the order of the two groups around as well.
        result.sort(
            key=lambda row: ((row[name] is None) != down, row[name]), reverse=down
        )
    return result
