from collections.abc import Callable

import numpy as np

from _load import load_solution

best_predictor = load_solution("vision-noise-prediction-loss").best_predictor


def ddpm_step(
    x_t: np.ndarray,
    eps_pred: np.ndarray,
    t: int,
    betas: np.ndarray,
    alpha_bars: np.ndarray,
    z: np.ndarray | None,
) -> np.ndarray:
    """One step back, from x_t to x_{t-1}, with the guess eps_pred of the noise
    and fresh noise z. All of one shape."""
    ...


def sample(
    predict: Callable[[np.ndarray, int], np.ndarray],
    betas: np.ndarray,
    shape: tuple[int, ...],
    rng: np.random.Generator,
) -> np.ndarray:
    """New pictures of this shape: from noise through all steps back,
    with the network predict(x, t)."""
    ...
