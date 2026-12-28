import numpy as np


def additive_scores(
    s: np.ndarray, H: np.ndarray, W: np.ndarray, U: np.ndarray, v: np.ndarray
) -> np.ndarray:
    """How much every source word matters to every state: v . tanh(W s + U h).

    s: (d_s,) or (I, d_s). H: (J, d_h). W: (a, d_s). U: (a, d_h). v: (a,).
    Result: (J,) or (I, J).
    """
    states = (s @ W.T)[..., None, :]  # one row that meets all words
    return np.tanh(states + H @ U.T) @ v
