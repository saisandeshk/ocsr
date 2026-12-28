import numpy as np


def gap_report(table: dict[str, np.ndarray], column: str) -> dict[str, float]:
    """For each other column: how far the rows with a gap in column lie from the rest,
    in standard deviations."""
    gap = np.isnan(table[column])
    if gap.all() or not gap.any():
        return {}
    report = {}
    for name, values in table.items():
        if name == column:
            continue
        there = ~np.isnan(values)
        with_gap, without = values[gap & there], values[~gap & there]
        report[name] = 0.0
        if len(with_gap) and len(without) and (scatter := values[there].std()) > 0:
            report[name] = float((with_gap.mean() - without.mean()) / scatter)
    return report
