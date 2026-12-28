import numpy as np


def fit(
    N: np.ndarray, loss: np.ndarray, floors: np.ndarray
) -> tuple[float, float, float]:
    """The (a, b, c) for which c + a * N ** -b is closest to the losses,
    with c from floors. N, loss: (K,)."""
    ...


def predict(N: float, law: tuple[float, float, float]) -> float:
    """The loss of a model with N weights by this law (a, b, c)."""
    ...
