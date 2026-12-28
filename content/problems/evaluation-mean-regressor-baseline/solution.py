import numpy as np


def best_constant(y: np.ndarray, loss: str, q: float = 0.5) -> float:
    """The single number with the smallest loss on these values.

    loss: "squared", "absolute" or "pinball".
    """
    if loss == "squared":
        return float(np.mean(y))
    if loss == "absolute":
        return float(np.median(y))
    if loss == "pinball":
        return float(np.quantile(y, q))
    raise ValueError(f'loss is {loss!r}, and can be "squared", "absolute" or "pinball"')


def constant_error(
    y_train: np.ndarray, y_test: np.ndarray, loss: str, q: float = 0.5
) -> float:
    """The mean loss on the test values of the number that is best
    for the training values."""
    d = y_test - best_constant(y_train, loss, q)
    losses = {
        "squared": d**2,
        "absolute": np.abs(d),
        "pinball": np.maximum(q * d, (q - 1) * d),
    }
    return float(losses[loss].mean())
