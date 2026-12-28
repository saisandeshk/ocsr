import pandas as pd


def rates(df: pd.DataFrame, group: str, kind: str, hit: str) -> pd.DataFrame:
    """The share of hits for each group and kind, and in the last row, "all",
    for each kind as a whole."""
    ...


def adjusted(df: pd.DataFrame, group: str, kind: str, hit: str) -> pd.Series:
    """The share of hits for each kind, if all kinds had the same mixture of groups."""
    ...
