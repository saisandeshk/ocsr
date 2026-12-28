import numpy as np

from _load import load_solution

forward = load_solution("hmm-forward-likelihood").forward


def backward(A: np.ndarray, B: np.ndarray, symbols: np.ndarray) -> np.ndarray:
    """How well each state explains all later symbols, (T, K),
    with rows that add up to 1."""
    ...


def posteriors(
    pi: np.ndarray, A: np.ndarray, B: np.ndarray, symbols: np.ndarray
) -> np.ndarray:
    """The probability of each state at each step, given all symbols, (T, K)."""
    ...
