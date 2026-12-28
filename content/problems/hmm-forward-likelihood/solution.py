import numpy as np


def forward(
    pi: np.ndarray, A: np.ndarray, B: np.ndarray, symbols: np.ndarray
) -> tuple[np.ndarray, float]:
    """(states, log_likelihood): how probable each state is after each step, (T, K),
    and ln P(symbols).

    pi: (K,). A: (K, K), from row to column. B: (K, M). symbols: (T,), whole numbers.
    """
    states, total = [], 0.0
    before = pi
    for symbol in symbols:
        together = before * B[:, symbol]
        seen = together.sum()
        states.append(together / seen)
        total += np.log(seen)
        before = states[-1] @ A
    return np.array(states), float(total)
