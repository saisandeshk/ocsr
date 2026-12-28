import numpy as np


def pca_fit(input: np.ndarray, n_components: int) -> dict[str, np.ndarray]:
    """{"mean": (D,), "components": (C, D), "explained_variance": (C,)},
    the largest variance first. input: (N, D)."""
    mean = input.mean(axis=0)
    _, stretch, directions = np.linalg.svd(input - mean, full_matrices=False)
    components = directions[:n_components]
    # A direction and its opposite are equally good: the largest number decides.
    largest = np.take_along_axis(
        components, np.abs(components).argmax(axis=1)[:, None], axis=1
    )
    return {
        "mean": mean,
        "components": components * np.sign(largest),
        "explained_variance": stretch[:n_components] ** 2 / (len(input) - 1),
    }


def pca_transform(model: dict[str, np.ndarray], input: np.ndarray) -> np.ndarray:
    """The coordinates of each row on the directions of the model.

    input: (M, D). Returns (M, C).
    """
    return (input - model["mean"]) @ model["components"].T
