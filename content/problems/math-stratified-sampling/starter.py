import numpy as np


def stratified_split(
    labels: np.ndarray, share: float, seed: int | None = None
) -> tuple[np.ndarray, np.ndarray]:
    """The rows for training and for testing, with the same share of every class
    in the test. labels: (N,)."""
    ...
