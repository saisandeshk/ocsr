import pandas as pd


def before(table: pd.DataFrame, found: pd.DataFrame) -> pd.DataFrame:
    """For each row of `found`, the row that stands directly in front
    of it in the whole table."""
    ...


def corrected(
    table: pd.DataFrame, found: pd.DataFrame, column: str, value: object
) -> pd.DataFrame:
    """A copy of the table in which the rows of `found` have this value
    in the column."""
    ...
