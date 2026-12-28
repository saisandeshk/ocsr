import pandas as pd


def suspicions(df: pd.DataFrame) -> dict[str, list[str]]:
    """What looks wrong in each column of a table: constants, numbers as text,
    spellings, codes for missing."""
    found = {}
    for name in df.columns:
        values = df[name].dropna()
        what = ["constant"] if values.nunique() <= 1 else []
        if len(values) and pd.api.types.is_numeric_dtype(values):
            if any((values == code).sum() >= 2 for code in CODES):
                what.append("a number for missing")
        elif len(values):
            if all(_reads_as_number(x) for x in values):
                what.append("numbers as text")
            if len({x.strip().casefold() for x in values}) < values.nunique():
                what.append("spellings")
        if what:
            found[name] = what
    return found


def _reads_as_number(text: str) -> bool:
    try:
        float(text.replace(",", ""))
    except ValueError:
        return False
    return True


# Ready to use:
CODES = (-1, -9, -99, -999, -9999, 999, 9999, 99999)
