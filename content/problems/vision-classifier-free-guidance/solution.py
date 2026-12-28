from collections.abc import Callable

import numpy as np

from _load import load_solution

ddim_sample = load_solution("vision-ddim-sampling-step").ddim_sample


def drop_condition(
    cond_ids: np.ndarray, p: float, null_id: int, rng: np.random.Generator
) -> np.ndarray:
    """A copy of the ids, (N,), in which each one is replaced by null_id
    with the probability p."""
    return np.where(rng.random(len(cond_ids)) < p, null_id, cond_ids)


def guided(
    model: Callable[[np.ndarray, int, np.ndarray], np.ndarray],
    cond_ids: np.ndarray,
    null_id: int,
    w: float,
) -> Callable[[np.ndarray, int], np.ndarray]:
    """A function predict(x, t) for x, (N, D),
    that goes w times as far as model(x, t, ids) from "without" to "with"."""
    ids = np.concatenate([cond_ids, np.full_like(cond_ids, null_id)])

    def predict(x: np.ndarray, t: int) -> np.ndarray:
        with_text, without = np.split(model(np.concatenate([x, x]), t, ids), 2)
        return without + w * (with_text - without)

    return predict


# Ready to use:


def two_classes(
    alpha_bars: np.ndarray,
) -> Callable[[np.ndarray, int, np.ndarray], np.ndarray]:
    """The perfect network for pictures around -1 (class 0) and +1 (class 1),
    with spread 0.5. Class 2: either."""

    def model(x: np.ndarray, t: int, ids: np.ndarray) -> np.ndarray:
        a = alpha_bars[t]
        spread = 0.25 * a + 1 - a
        likely = np.tanh(
            np.sqrt(a) * x / spread
        )  # the mean of -1 and +1, weighted by how well they fit
        middle = np.where(ids[:, None] == 2, likely, 2.0 * ids[:, None] - 1)
        return np.sqrt(1 - a) * (x - np.sqrt(a) * middle) / spread

    return model
