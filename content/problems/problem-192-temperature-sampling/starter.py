import numpy as np


def solve(logits: np.ndarray, temperature: float) -> np.ndarray:
    """The probabilities of the next token at this temperature.

    logits: (V,), a list or an array. Returns (V,).
    """
    ...
