import numpy as np

from _load import load_solution

matrix_power = load_solution("research-shampoo-inverse-root").matrix_power

State = tuple[np.ndarray, np.ndarray]


def start(shape: tuple[int, int], eps: float = 1e-4) -> State:
    """The matrices L, (m, m), and R, (n, n), before the first step."""
    ...


def shampoo_step(
    W: np.ndarray, G: np.ndarray, state: State, lr: float
) -> tuple[np.ndarray, State]:
    """The weights (m, n) after one step with the gradient G, and the new state."""
    ...


def lopsided(G: np.ndarray, state: State) -> tuple[float, float]:
    """The largest singular value divided by the smallest,
    for the gradient and for the corrected gradient."""
    ...
