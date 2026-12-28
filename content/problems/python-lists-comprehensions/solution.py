from typing import Any


def records(header: list[str], rows: list[list[Any]]) -> list[dict[str, Any]]:
    """One dictionary for each row, from the name of a column to the value.

    A ValueError names a row of another length.
    """
    for number, row in enumerate(rows, 1):
        if len(row) != len(header):
            raise ValueError(
                f"row {number} has {len(row)} values for {len(header)} columns"
            )
    return [dict(zip(header, row)) for row in rows]


def columns(header: list[str], rows: list[list[Any]]) -> dict[str, list[Any]]:
    """The values of each column from the first row to the last.

    A ValueError names a row of another length.
    """
    table = records(header, rows)
    return {name: [record[name] for record in table] for name in header}
