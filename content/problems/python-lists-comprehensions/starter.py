from typing import Any


def records(header: list[str], rows: list[list[Any]]) -> list[dict[str, Any]]:
    """One dictionary for each row, from the name of a column to the value.

    A ValueError names a row of another length.
    """
    ...


def columns(header: list[str], rows: list[list[Any]]) -> dict[str, list[Any]]:
    """The values of each column from the first row to the last.

    A ValueError names a row of another length.
    """
    ...
