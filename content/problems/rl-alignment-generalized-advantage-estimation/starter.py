import numpy as np


def gae(
    rewards: np.ndarray, values: np.ndarray, last_value: float, gamma: float, lam: float
) -> tuple[np.ndarray, np.ndarray]:
    """The advantage of each token, and what the value model should have predicted
    there, both (T,).

    values[t]: the reward that was expected before token t.
    last_value: the one after the last token.
    """
    ...
