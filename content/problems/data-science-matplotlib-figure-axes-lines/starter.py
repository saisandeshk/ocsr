import numpy as np
from matplotlib.axes import Axes


def growth_chart(ax: Axes, days: np.ndarray, series: dict[str, np.ndarray]) -> None:
    """One line for each entry of `series`, on a logarithmic y axis,
    with labels and a legend."""
    ...


def doubling_time(days: np.ndarray, values: np.ndarray) -> float:
    """In how many days the values, (T,), double,
    from a straight line through their logarithms."""
    ...
