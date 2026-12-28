import numpy as np

from _load import load_solution

scaled_dot_product_attention = load_solution(
    "seq-attention-scaled-dot-product"
).scaled_dot_product_attention


def row_wise_attention(
    table: np.ndarray, w_query: np.ndarray, w_key: np.ndarray, w_value: np.ndarray
) -> np.ndarray:
    """What each cell takes from the cells of its row, (R, C, d). Each w is (d, d)."""
    ...


def column_wise_attention(
    table: np.ndarray, w_query: np.ndarray, w_key: np.ndarray, w_value: np.ndarray
) -> np.ndarray:
    """What each cell takes from the cells of its column, (R, C, d).

    Each w is (d, d).
    """
    ...


def two_way_attention_block(
    table: np.ndarray, row_weights: tuple, col_weights: tuple
) -> np.ndarray:
    """A table, (R, C, d), after attention along the rows and then along the columns.

    row_weights and col_weights: triples (w_query, w_key, w_value), each (d, d).
    """
    ...
