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
    mean = (x_t - betas[t] / np.sqrt(1 - alpha_bars[t]) * eps_pred) / np.sqrt(
        1 - betas[t]
    )
    return mean + np.sqrt(betas[t]) * z if t > 0 else mean


def sample(
    predict: Callable[[np.ndarray, int], np.ndarray],
    betas: np.ndarray,
    shape: tuple[int, ...],
    rng: np.random.Generator,
) -> np.ndarray:
    """New pictures of this shape: from noise through all steps back,
    with the network predict(x, t)."""
    alpha_bars = np.cumprod(1 - betas)
    x = rng.normal(size=shape)
    for t in reversed(range(len(betas))):
        z = rng.normal(size=shape) if t > 0 else None
        x = ddpm_step(x, predict(x, t), t, betas, alpha_bars, z)
    return x
