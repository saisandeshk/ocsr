import numpy as np


def solve(logits: np.ndarray, temperature: float) -> np.ndarray:
    """The probabilities of the next token at this temperature.

    logits: (V,), a list or an array. Returns (V,).
    """
    z = np.asarray(logits, dtype=float)
    if temperature == 0:
        only = np.zeros_like(z)
        only[np.argmax(z)] = 1.0
        return only
    p = np.exp((z - z.max()) / temperature)
    return p / p.sum()
