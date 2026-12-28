import pandas as pd


def rates(df: pd.DataFrame, group: str, kind: str, hit: str) -> pd.DataFrame:
    """The share of hits for each group and kind, and in the last row, "all",
    for each kind as a whole."""
    table = df.pivot_table(index=group, columns=kind, values=hit, aggfunc="mean")
    table.loc["all"] = df.groupby(kind)[hit].mean()
    return table


def adjusted(df: pd.DataFrame, group: str, kind: str, hit: str) -> pd.Series:
    """The share of hits for each kind, if all kinds had the same mixture of groups."""
    table = rates(df, group, kind, hit).drop(index="all")
    weights = df[group].value_counts(normalize=True)
    return table.mul(weights, axis=0).sum()
