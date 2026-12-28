import numpy as np


def scaled_dot_product_attention(
    Q: np.ndarray, K: np.ndarray, V: np.ndarray, scale: float | None = None
) -> np.ndarray:
    """Attention with a scale of your choice: sqrt(d) if none is given,
    and a lookup for 0.

    Q: (m, d). K: (n, d). V: (n, p). Result: (m, p).
    """
    ...
