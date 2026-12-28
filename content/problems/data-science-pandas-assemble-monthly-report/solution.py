import numpy as np
import pandas as pd


def monthly(orders: pd.DataFrame, until: str) -> pd.DataFrame:
    """Orders, revenue and growth for every month,
    also for those in which nothing was sold."""
    month = pd.to_datetime(orders["date"]).dt.to_period("M")
    months = pd.period_range(month.min(), until, freq="M")
    amounts = orders["amount"].groupby(month)
    table = pd.DataFrame(
        {
            "orders": amounts.size().reindex(months, fill_value=0),
            "revenue": amounts.sum().reindex(months, fill_value=0),
            "complete": months.end_time.normalize() <= pd.Timestamp(until),
        }
    )
    past = table["revenue"].shift(1).replace(0, np.nan)
    table["growth"] = (table["revenue"] / past - 1).where(table["complete"])
    table.index = months.strftime("%Y-%m")
    return table
