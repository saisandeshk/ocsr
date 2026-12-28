import numpy as np


def hippo(N: int) -> tuple[np.ndarray, np.ndarray]:
    """The fixed matrix A, (N, N), and the vector B, (N,)."""
    B = np.sqrt(2 * np.arange(N) + 1)
    return -np.tril(np.outer(B, B), -1) - np.diag(np.arange(1.0, N + 1)), B


def remember(signal: np.ndarray, N: int) -> np.ndarray:
    """The state of N numbers after all values of the signal have come in,
    one after the other."""
    A, B = hippo(N)
    state, one = np.zeros(N), np.eye(N)
    for k, value in enumerate(signal, start=1):
        state = np.linalg.solve(one - A / k, state + B * value / k)
    return state


def recall(state: np.ndarray, T: int) -> np.ndarray:
    """The signal as the state remembers it, (T,)."""
    s = 2 * (np.arange(T) + 0.5) / T - 1
    N = len(state)
    return legendre(s, N) @ (state * np.sqrt(2 * np.arange(N) + 1))


def legendre(s: np.ndarray, N: int) -> np.ndarray:
    return np.polynomial.legendre.legvander(s, N - 1)
