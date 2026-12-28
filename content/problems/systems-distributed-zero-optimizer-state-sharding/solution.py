import numpy as np

from _load import load_solution

partition_bounds = load_solution("research-zero-partition-bounds").partition_bounds

State = tuple[np.ndarray, np.ndarray]


def adam(
    w: np.ndarray, g: np.ndarray, m: np.ndarray, v: np.ndarray, t: int
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    m = 0.9 * m + 0.1 * g
    v = 0.999 * v + 0.001 * g**2
    step = m / (1 - 0.9**t) / (np.sqrt(v / (1 - 0.999**t)) + 1e-8)
    return w - 0.001 * step, m, v


def zero_step(
    weights: np.ndarray, grads: np.ndarray, states: list[State], t: int
) -> tuple[np.ndarray, list[State]]:
    """One step in which each GPU updates only its own slice of the weights.

    weights: (D,). grads: (N, D), a row for each GPU.
    states: for each GPU its slice of m and of v. t: from 1.
    Returns the new weights, (D,), and the new states.
    """
    slices, new_states = [], []
    for rank, (m, v) in enumerate(states):
        start, end = partition_bounds(len(weights), len(states), rank)
        average = grads[:, start:end].mean(axis=0)
        w, m, v = adam(weights[start:end], average, m, v, t)
        slices.append(w)
        new_states.append((m, v))
    return np.concatenate(slices), new_states
