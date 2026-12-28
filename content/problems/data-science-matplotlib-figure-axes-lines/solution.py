import numpy as np
from matplotlib.axes import Axes


def growth_chart(ax: Axes, days: np.ndarray, series: dict[str, np.ndarray]) -> None:
    """One line for each entry of `series`, on a logarithmic y axis,
    with labels and a legend."""
    for name, values in series.items():
        ax.plot(days, values, label=name)
    ax.set_yscale("log")
    ax.set_xlabel("day")
    ax.set_ylabel("people")
    ax.legend()


def doubling_time(days: np.ndarray, values: np.ndarray) -> float:
    """In how many days the values, (T,), double,
    from a straight line through their logarithms."""
    slope, _ = np.polyfit(days, np.log(values), 1)
    return float(np.log(2) / slope)
