import pandas as pd


def suspicions(df: pd.DataFrame) -> dict[str, list[str]]:
    """What looks wrong in each column of a table: constants, numbers as text,
    spellings, codes for missing."""
    ...


# Ready to use:
CODES = (-1, -9, -99, -999, -9999, 999, 9999, 99999)
