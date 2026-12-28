import numpy as np


def gap_report(table: dict[str, np.ndarray], column: str) -> dict[str, float]:
    """For each other column: how far the rows with a gap in column lie from the rest,
    in standard deviations."""
    ...
