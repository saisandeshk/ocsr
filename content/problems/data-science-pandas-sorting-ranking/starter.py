import pandas as pd


def arranged(df: pd.DataFrame, keys: list[tuple[str, str | list]]) -> pd.DataFrame:
    """The rows in the order of several keys, each going up, down,
    or along a list of values."""
    ...
