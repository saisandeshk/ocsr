import numpy as np

from _load import load_solution

matrix_power = load_solution("research-shampoo-inverse-root").matrix_power

State = tuple[np.ndarray, np.ndarray]


def start(shape: tuple[int, int], eps: float = 1e-4) -> State:
    """The matrices L, (m, m), and R, (n, n), before the first step."""
    m, n = shape
    return eps * np.eye(m), eps * np.eye(n)


def shampoo_step(
    W: np.ndarray, G: np.ndarray, state: State, lr: float
) -> tuple[np.ndarray, State]:
    """The weights (m, n) after one step with the gradient G, and the new state."""
    L, R = state
    state = L + G @ G.T, R + G.T @ G
    return W - lr * corrected(G, state), state


def corrected(G: np.ndarray, state: State) -> np.ndarray:
    L, R = state
    return matrix_power(L, -0.25) @ G @ matrix_power(R, -0.25)


def lopsided(G: np.ndarray, state: State) -> tuple[float, float]:
    """The largest singular value divided by the smallest,
    for the gradient and for the corrected gradient."""
    before, after = (
        np.linalg.svd(M, compute_uv=False) for M in (G, corrected(G, state))
    )
    return float(before[0] / before[-1]), float(after[0] / after[-1])
