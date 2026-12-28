import numpy as np
from matplotlib.axes import Axes


def apart(places: np.ndarray, gap: float) -> np.ndarray:
    """The places, (N,), moved up where they are closer than `gap` to the one below."""
    ...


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
    ...
