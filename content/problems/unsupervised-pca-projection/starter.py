import numpy as np


def pca_fit(input: np.ndarray, n_components: int) -> dict[str, np.ndarray]:
    """{"mean": (D,), "components": (C, D), "explained_variance": (C,)},
    the largest variance first. input: (N, D)."""
    ...


def pca_transform(model: dict[str, np.ndarray], input: np.ndarray) -> np.ndarray:
    """The coordinates of each row on the directions of the model.

    input: (M, D). Returns (M, C).
    """
    ...
