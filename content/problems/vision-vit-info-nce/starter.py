import numpy as np


def info_nce(
    images: np.ndarray, texts: np.ndarray, temperature: float = 0.07
) -> tuple[float, np.ndarray]:
    """The loss of picking the right caption for each picture,
    and its derivatives by the scores, (N, N).
    images, texts: (N, D), row i of one belongs to row i of the other."""
    ...
