import numpy as np


def viterbi(
    pi: np.ndarray, A: np.ndarray, B: np.ndarray, symbols: np.ndarray
) -> tuple[np.ndarray, float]:
    """(path, log_probability): the most probable states for all symbols, (T,),
    and how probable both are together.

    pi: (K,). A: (K, K), from row to column. B: (K, M). symbols: (T,), whole numbers.
    """
    ...
