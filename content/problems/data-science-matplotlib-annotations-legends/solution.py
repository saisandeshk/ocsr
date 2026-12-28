import numpy as np
from matplotlib.axes import Axes


def apart(places: np.ndarray, gap: float) -> np.ndarray:
    """The places, (N,), moved up where they are closer than `gap` to the one below."""
    moved = np.array(places, dtype=float)
    last = -np.inf
    for i in np.argsort(places, kind="stable"):
        if moved[i] < last + gap - 1e-9:
            moved[i] = last + gap
        last = moved[i]
    return moved


def tell(
    ax: Axes,
    x: np.ndarray,
    series: dict[str, np.ndarray],
    main: str,
    title: str,
    gap: float,
) -> None:
    """All lines in gray and one in color, with their names at their ends,
    and what one should see as the title."""
    heights = apart(np.array([float(values[-1]) for values in series.values()]), gap)
    for (name, values), height in zip(series.items(), heights, strict=True):
        color = "tab:orange" if name == main else "0.7"
        ax.plot(x, values, color=color)
        ax.text(x[-1], height, name, color=color, va="center")
    ax.set_title(title, loc="left")
