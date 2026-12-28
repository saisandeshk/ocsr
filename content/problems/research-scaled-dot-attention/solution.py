import numpy as np


def scaled_dot_product_attention(
    Q: np.ndarray, K: np.ndarray, V: np.ndarray, scale: float | None = None
) -> np.ndarray:
    """Attention with a scale of your choice: sqrt(d) if none is given,
    and a lookup for 0.

    Q: (m, d). K: (n, d). V: (n, p). Result: (m, p).
    """
    if scale is None:
        scale = np.sqrt(Q.shape[-1])
    scores = Q @ K.T
    scores = scores - scores.max(
        axis=-1, keepdims=True
    )  # the best key of each row is at 0
    if scale == 0:
        w = (scores == 0).astype(float)
    else:
        w = np.exp(scores / scale)
    return w / w.sum(axis=-1, keepdims=True) @ V
