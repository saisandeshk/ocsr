import numpy as np


def class_vectors(prompts: list[np.ndarray]) -> np.ndarray:
    """One direction of length 1 for each class, (K, D),
    from the vectors of its sentences, each (M_k, D)."""
    return unit(np.array([unit(sentences).mean(axis=0) for sentences in prompts]))


def classify(
    images: np.ndarray, classes: np.ndarray, scale: float = 100.0
) -> np.ndarray:
    """The probability of each class for each picture, (N, K).

    images: (N, D). classes: (K, D).
    """
    scores = scale * unit(images) @ unit(classes).T
    odds = np.exp(scores - scores.max(axis=1, keepdims=True))
    return odds / odds.sum(axis=1, keepdims=True)


def unit(vectors: np.ndarray) -> np.ndarray:
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
