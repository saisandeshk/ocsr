import numpy as np

from _load import load_solution

_moments = load_solution("dl-training-adam-bias-correction")
update_moments, bias_correct = _moments.update_moments, _moments.bias_correct


def adam_step(
    params: list[np.ndarray],
    grads: list[np.ndarray],
    m_list: list[np.ndarray],
    v_list: list[np.ndarray],
    t: int,
    lr: float = 0.001,
    beta1: float = 0.9,
    beta2: float = 0.999,
    eps: float = 1e-8,
) -> tuple[list[np.ndarray], list[np.ndarray], list[np.ndarray]]:
    """Step t of Adam (1 for the first), for every array.

    Returns (new_params, new_m_list, new_v_list).
    """
    ...
