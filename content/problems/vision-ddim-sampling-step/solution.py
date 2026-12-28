from collections.abc import Callable

import numpy as np

from _load import load_solution

best_predictor = load_solution("vision-noise-prediction-loss").best_predictor


def ddim_step(
    x_t: np.ndarray, eps_pred: np.ndarray, t: int, t_prev: int, alpha_bars: np.ndarray
) -> np.ndarray:
    """From noise level t to level t_prev, where -1 is the clean picture,
    with the guess eps_pred of the noise."""
    bar, bar_prev = (alpha_bars[level] if level >= 0 else 1.0 for level in (t, t_prev))
    clean = (x_t - np.sqrt(1 - bar) * eps_pred) / np.sqrt(bar)
    return np.sqrt(bar_prev) * clean + np.sqrt(1 - bar_prev) * eps_pred


def ddim_sample(
    predict: Callable[[np.ndarray, int], np.ndarray],
    x: np.ndarray,
    steps: int,
    alpha_bars: np.ndarray,
) -> np.ndarray:
    """The clean pictures that the noise x leads to, in steps calls of predict."""
    levels = np.rint(np.linspace(len(alpha_bars) - 1, 0, steps)).astype(int).tolist()
    for t, t_prev in zip(levels, [*levels[1:], -1]):
        x = ddim_step(x, predict(x, t), t, t_prev, alpha_bars)
    return x
