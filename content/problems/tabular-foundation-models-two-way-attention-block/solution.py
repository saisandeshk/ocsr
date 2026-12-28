import numpy as np

from _load import load_solution

scaled_dot_product_attention = load_solution(
    "seq-attention-scaled-dot-product"
).scaled_dot_product_attention


def row_wise_attention(
    table: np.ndarray, w_query: np.ndarray, w_key: np.ndarray, w_value: np.ndarray
) -> np.ndarray:
    """What each cell takes from the cells of its row, (R, C, d). Each w is (d, d)."""
    return scaled_dot_product_attention(
        table @ w_query, table @ w_key, table @ w_value
    )[0]


def column_wise_attention(
    table: np.ndarray, w_query: np.ndarray, w_key: np.ndarray, w_value: np.ndarray
) -> np.ndarray:
    """What each cell takes from the cells of its column, (R, C, d).

    Each w is (d, d).
    """
    turned = np.swapaxes(table, 0, 1)
    return np.swapaxes(row_wise_attention(turned, w_query, w_key, w_value), 0, 1)


def two_way_attention_block(
    table: np.ndarray, row_weights: tuple, col_weights: tuple
) -> np.ndarray:
    """A table, (R, C, d), after attention along the rows and then along the columns.

    row_weights and col_weights: triples (w_query, w_key, w_value), each (d, d).
    """
    table = table + row_wise_attention(table, *row_weights)
    return table + column_wise_attention(table, *col_weights)
