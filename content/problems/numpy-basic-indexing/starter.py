import numpy as np


def block(table: np.ndarray, rows: list[int], columns: list[int]) -> np.ndarray:
    """Every chosen row at every chosen column, (R, K) for R rows and K columns.

    table: (N, D).
    """
    ...


def set_block(
    table: np.ndarray, rows: list[int], columns: list[int], value: float | np.ndarray
) -> None:
    """Writes a number, or an array (R, K), into this block
    of the table (N, D) itself."""
    ...


def risk(covariance: np.ndarray, chosen: list[int], weights: np.ndarray) -> float:
    """The spread of a sum of K chosen shares with these weights, (K,).

    covariance: (D, D) for all of them.
    """
    ...
