import numpy as np


def allowed(real: np.ndarray) -> np.ndarray:
    """Which token may look at which, (B, T, T): at real ones that are not later,
    and always at itself.

    real: (B, T), True where a real token stands.
    """
    ...


def masked_attention(
    scores: np.ndarray, values: np.ndarray, real: np.ndarray
) -> np.ndarray:
    """What each token gets from the tokens that it may look at, (B, T, d),
    and 0 for filler.

    scores: (B, T, T). values: (B, T, d).
    """
    ...
