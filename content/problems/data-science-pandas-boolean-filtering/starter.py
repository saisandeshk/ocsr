import operator

import pandas as pd

FITS = {
    ">=": operator.ge,
    "<=": operator.le,
    "==": operator.eq,
    "!=": operator.ne,
    "in": lambda column, values: column.isin(values),
    "not in": lambda column, values: ~column.isin(values),
}


def narrowed(
    df: pd.DataFrame, steps: list[tuple[str, str, object]]
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The rows that pass all steps, and a report on how many each step has
    cost, and why."""
    ...
