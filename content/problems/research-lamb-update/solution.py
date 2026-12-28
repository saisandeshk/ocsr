import numpy as np

from _load import load_solution

_moments = load_solution("dl-training-adam-bias-correction")
update_moments, bias_correct = _moments.update_moments, _moments.bias_correct


def lamb_step(
    w: np.ndarray,
    g: np.ndarray,
    m: np.ndarray,
    v: np.ndarray,
    t: int,
    lr: float,
    beta1: float = 0.9,
    beta2: float = 0.999,
    eps: float = 1e-6,
    decay: float = 0.01,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Step t (1 for the first) for one layer: the new weights and the new averages.

    All arrays have the same shape.
    """
    m, v = update_moments(m, v, g, beta1, beta2)
    r = (
        bias_correct(m, beta1, t) / (np.sqrt(bias_correct(v, beta2, t)) + eps)
        + decay * w
    )
    size, length = np.linalg.norm(w), np.linalg.norm(r)
    trust = size / length if size > 0 and length > 0 else 1.0
    return w - lr * trust * r, m, v
