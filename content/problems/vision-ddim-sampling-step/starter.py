from collections.abc import Callable

import numpy as np

from _load import load_solution

best_predictor = load_solution("vision-noise-prediction-loss").best_predictor


def ddim_step(
    x_t: np.ndarray, eps_pred: np.ndarray, t: int, t_prev: int, alpha_bars: np.ndarray
) -> np.ndarray:
    """From noise level t to level t_prev, where -1 is the clean picture,
    with the guess eps_pred of the noise."""
    ...


def ddim_sample(
    predict: Callable[[np.ndarray, int], np.ndarray],
    x: np.ndarray,
    steps: int,
    alpha_bars: np.ndarray,
) -> np.ndarray:
    """The clean pictures that the noise x leads to, in steps calls of predict."""
    ...
