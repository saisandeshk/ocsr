import numpy as np


def fit(
    N: np.ndarray, loss: np.ndarray, floors: np.ndarray
) -> tuple[float, float, float]:
    """The (a, b, c) for which c + a * N ** -b is closest to the losses,
    with c from floors. N, loss: (K,)."""
    best, least = None, np.inf
    for c in floors:
        if c >= loss.min():
            continue
        slope, start = np.polyfit(np.log(N), np.log(loss - c), 1)
        law = float(np.exp(start)), float(-slope), float(c)
        error = np.mean((predict(N, law) - loss) ** 2)
        if error < least:
            best, least = law, error
    return best


def predict(N: float, law: tuple[float, float, float]) -> float:
    """The loss of a model with N weights by this law (a, b, c)."""
    a, b, c = law
    return c + a * N**-b
