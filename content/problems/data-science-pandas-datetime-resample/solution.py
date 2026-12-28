import pandas as pd


def daily(readings: pd.Series, zone: str) -> pd.DataFrame:
    """The sum of the readings of each local day, how many hours this day has,
    and the mean per hour."""
    total = readings.tz_convert(zone).resample("D").sum()
    length = (total.index + pd.DateOffset(days=1)) - total.index
    hours = (length / pd.Timedelta(hours=1)).astype(int)
    return pd.DataFrame({"total": total, "hours": hours, "per hour": total / hours})
