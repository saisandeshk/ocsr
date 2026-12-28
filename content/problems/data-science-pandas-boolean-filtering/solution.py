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
    report = []
    for column, how, value in steps:
        there = df[column].notna()
        good = there & FITS[how](df[column], value)
        report.append(
            (
                f"{column} {how} {value}",
                int((there & ~good).sum()),
                int((~there).sum()),
                int(good.sum()),
            )
        )
        df = df[good]
    return df, pd.DataFrame(report, columns=["step", "failed", "missing", "left"])
