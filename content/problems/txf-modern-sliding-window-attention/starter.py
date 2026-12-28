import numpy as np

from _load import load_solution

scaled_dot_product_attention = load_solution(
    "seq-attention-scaled-dot-product"
).scaled_dot_product_attention


def build_sliding_window_mask(seq_len: int, window_size: int) -> np.ndarray:
    """0 for the window_size positions that end with the word itself, -inf for all
    others. (seq_len, seq_len)."""
    ...


def sliding_window_attention(
    query: np.ndarray, key: np.ndarray, value: np.ndarray, window_size: int
) -> tuple[np.ndarray, np.ndarray]:
    """Attention in which each position sees only its window.

    query, key, value: (..., T, d). Returns output, weights.
    """
    ...


def reach(window_size: int, num_layers: int) -> int:
    """How many positions can have an influence on one output of a stack,
    itself included."""
    ...
