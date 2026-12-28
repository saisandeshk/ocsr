import numpy as np


def alpha_bars(betas: np.ndarray) -> np.ndarray:
    """How much of the picture's variance is left after each step.

    betas: (T,). Returns (T,).
    """
    return np.cumprod(1 - betas)


def cosine_alpha_bars(T: int, s: float = 0.008) -> np.ndarray:
    """The same for the cosine schedule, which says directly how it falls.

    Returns (T,).
    """
    f = np.cos((np.arange(T + 1) / T + s) / (1 + s) * np.pi / 2) ** 2
    return f[1:] / f[0]


def betas_from(bars: np.ndarray, largest: float = 0.999) -> np.ndarray:
    """The share of noise in each step that leads to these bars, (T,),
    and never more than `largest`. Returns (T,)."""
    before = np.concatenate([[1.0], bars[:-1]])
    return np.minimum(1 - bars / before, largest)


# Ready to use:


def linear_betas(T: int, start: float, end: float) -> np.ndarray:
    """T shares of noise that grow in equal steps. Returns (T,)."""
    return np.linspace(start, end, T)
