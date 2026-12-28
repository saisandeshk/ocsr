from matplotlib.axes import Axes


def bars(ax: Axes, values: dict[str, float]) -> None:
    """Horizontal bars from the largest at the top to the smallest, with their numbers,
    on an axis that contains 0."""
    items = sorted(reversed(values.items()), key=lambda item: item[1])
    container = ax.barh([name for name, _ in items], [value for _, value in items])
    ax.bar_label(container, labels=[f"{value:g}" for _, value in items], padding=3)
    ax.set_xticks([])


def exaggeration(values: dict[str, float], start: float) -> float:
    """How many times as large the ratio of the longest to the shortest bar looks,
    if the axis begins at `start`."""
    low, high = min(values.values()), max(values.values())
    return (high - start) / (low - start) / (high / low)
