import numpy as np


def allowed(real: np.ndarray) -> np.ndarray:
    """Which token may look at which, (B, T, T): at real ones that are not later,
    and always at itself.

    real: (B, T), True where a real token stands.
    """
    T = real.shape[1]
    earlier = np.tril(np.ones((T, T), dtype=bool))
    return earlier & real[:, None, :] | np.eye(T, dtype=bool)


def masked_attention(
    scores: np.ndarray, values: np.ndarray, real: np.ndarray
) -> np.ndarray:
    """What each token gets from the tokens that it may look at, (B, T, d),
    and 0 for filler.

    scores: (B, T, T). values: (B, T, d).
    """
    seen = np.where(allowed(real), scores, -np.inf)
    seen = np.where(real[:, :, None], seen, 0.0)
    weights = np.exp(seen - seen.max(axis=-1, keepdims=True))
    weights /= weights.sum(axis=-1, keepdims=True)
    mixed = weights @ np.where(real[..., None], values, 0.0)
    return np.where(real[..., None], mixed, 0.0)
