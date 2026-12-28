from typing import Any


def sort_by(rows: list[dict[str, Any]], *columns: str) -> list[dict[str, Any]]:
    """The rows sorted by these columns, the most important one first.

    "-name" goes from the largest to the smallest.
    """
    ...
