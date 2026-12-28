import pandas as pd


def arranged(df: pd.DataFrame, keys: list[tuple[str, str | list]]) -> pd.DataFrame:
    """The rows in the order of several keys, each going up, down,
    or along a list of values."""
    df = df.copy()
    for column, order in reversed(keys):
        key = df[column]
        if isinstance(order, list):
            key = key.map({value: place for place, value in enumerate(order)})
        places = (
            key.reset_index(drop=True)
            .sort_values(ascending=order != "down", kind="stable")
            .index
        )
        df = df.iloc[places]
    return df
