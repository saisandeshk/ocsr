import numpy as np

from _load import load_solution

scaled_dot_product_attention = load_solution(
    "seq-attention-scaled-dot-product"
).scaled_dot_product_attention


def build_causal_mask(seq_len: int) -> np.ndarray:
    """0 where position i may look at position j, and -inf where j comes later.

    (seq_len, seq_len).
    """
    ...


def causal_attention(x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Every position looks at itself and those before it.

    x, output: (..., T, d). weights: (..., T, T).
    """
    ...
