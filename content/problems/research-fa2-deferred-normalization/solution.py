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
    m, l, o = state
    scores = Q @ K.T / np.sqrt(Q.shape[1])
    top = np.maximum(m, scores.max(axis=1))
    old = np.exp(m - top)  # brings the old sums to the new measure
    weights = np.exp(scores - top[:, None])
    return top, old * l + weights.sum(axis=1), old[:, None] * o + weights @ V


def finish(state: State) -> np.ndarray:
    """The output of attention, (B, d_v)."""
    _, l, o = state
    return o / l[:, None]
