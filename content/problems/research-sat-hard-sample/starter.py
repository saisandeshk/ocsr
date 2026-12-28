import numpy as np


def draw_places(scores: np.ndarray, n: int, rng: np.random.Generator) -> np.ndarray:
    """n places, (n,), drawn with the softmax of the scores (L,) as probabilities."""
    ...


def exact_gradient(scores: np.ndarray, rewards: np.ndarray) -> np.ndarray:
    """The gradient of the mean reward for the scores, (L,),
    if the reward of every place is known, (L,)."""
    ...


def hard_gradient(
    scores: np.ndarray, places: np.ndarray, rewards: np.ndarray, baseline: float = 0.0
) -> np.ndarray:
    """The same gradient, (L,), estimated from n looks.

    places: (n,), where they went. rewards: (n,), what they brought.
    """
    ...
