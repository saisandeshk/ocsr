import numpy as np

State = tuple[np.ndarray, np.ndarray, np.ndarray]


def empty_state(B: int, d_v: int) -> State:
    return np.full(B, -np.inf), np.zeros(B), np.zeros((B, d_v))


def absorb(state: State, Q: np.ndarray, K: np.ndarray, V: np.ndarray) -> State:
    """The state (m, l, o) after another tile of keys and values.

    m: (B,), the largest score. l: (B,), the sum of the weights.
    o: (B, d_v), the weighted sum of the values.
    Q: (B, d). K: (T, d). V: (T, d_v).
    """
    ...


def finish(state: State) -> np.ndarray:
    """The output of attention, (B, d_v)."""
    ...
