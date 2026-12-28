import numpy as np


def viterbi(
    pi: np.ndarray, A: np.ndarray, B: np.ndarray, symbols: np.ndarray
) -> tuple[np.ndarray, float]:
    """(path, log_probability): the most probable states for all symbols, (T,),
    and how probable both are together.

    pi: (K,). A: (K, K), from row to column. B: (K, M). symbols: (T,), whole numbers.
    """
    with np.errstate(divide="ignore"):
        log_pi, log_A, log_B = np.log(pi), np.log(A), np.log(B)
    best = log_pi + log_B[:, symbols[0]]
    came_from = []
    for symbol in symbols[1:]:
        ways = best[:, None] + log_A
        came_from.append(ways.argmax(axis=0))
        best = ways.max(axis=0) + log_B[:, symbol]
    path = [int(best.argmax())]
    for before in reversed(came_from):
        path.append(int(before[path[-1]]))
    return np.array(path[::-1]), float(best.max())
