from matplotlib.axes import Axes


def bars(ax: Axes, values: dict[str, float]) -> None:
    """Horizontal bars from the largest at the top to the smallest, with their numbers,
    on an axis that contains 0."""
    ...


def exaggeration(values: dict[str, float], start: float) -> float:
    """How many times as large the ratio of the longest to the shortest bar looks,
    if the axis begins at `start`."""
    ...
