import numpy as np

from _load import load_solution

forward = load_solution("hmm-forward-likelihood").forward


def backward(A: np.ndarray, B: np.ndarray, symbols: np.ndarray) -> np.ndarray:
    """How well each state explains all later symbols, (T, K),
    with rows that add up to 1."""
    K = len(A)
    b = np.full((len(symbols), K), 1 / K)
    for t in range(len(symbols) - 2, -1, -1):
        row = A @ (B[:, symbols[t + 1]] * b[t + 1])
        b[t] = row / row.sum()
    return b


def posteriors(
    pi: np.ndarray, A: np.ndarray, B: np.ndarray, symbols: np.ndarray
) -> np.ndarray:
    """The probability of each state at each step, given all symbols, (T, K)."""
    both = forward(pi, A, B, symbols)[0] * backward(A, B, symbols)
    return both / both.sum(axis=1, keepdims=True)
