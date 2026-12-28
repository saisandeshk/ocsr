import numpy as np

from _load import load_solution

adam_step = load_solution("dl-training-adam-full-update").adam_step


def adamw_step(
    params: list[np.ndarray],
    grads: list[np.ndarray],
    m_list: list[np.ndarray],
    v_list: list[np.ndarray],
    t: int,
    lr: float = 0.001,
    beta1: float = 0.9,
    beta2: float = 0.999,
    eps: float = 1e-8,
    weight_decay: float = 0.01,
) -> tuple[list[np.ndarray], list[np.ndarray], list[np.ndarray]]:
    """Step t of AdamW (1 for the first), for every array.

    Returns (new_params, new_m_list, new_v_list).
    """
    shrunk = [param * (1 - lr * weight_decay) for param in params]
    return adam_step(shrunk, grads, m_list, v_list, t, lr, beta1, beta2, eps)
