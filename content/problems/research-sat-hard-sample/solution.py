import numpy as np


def softmax(scores: np.ndarray) -> np.ndarray:
    e = np.exp(scores - scores.max())
    return e / e.sum()


def draw_places(scores: np.ndarray, n: int, rng: np.random.Generator) -> np.ndarray:
    """n places, (n,), drawn with the softmax of the scores (L,) as probabilities."""
    return rng.choice(len(scores), size=n, p=softmax(scores))


def exact_gradient(scores: np.ndarray, rewards: np.ndarray) -> np.ndarray:
    """The gradient of the mean reward for the scores, (L,),
    if the reward of every place is known, (L,)."""
    alpha = softmax(scores)
    return alpha * (rewards - alpha @ rewards)


def hard_gradient(
    scores: np.ndarray, places: np.ndarray, rewards: np.ndarray, baseline: float = 0.0
) -> np.ndarray:
    """The same gradient, (L,), estimated from n looks.

    places: (n,), where they went. rewards: (n,), what they brought.
    """
    gain = rewards - baseline
    looked = np.bincount(places, weights=gain, minlength=len(scores)) / len(places)
    return looked - gain.mean() * softmax(scores)
