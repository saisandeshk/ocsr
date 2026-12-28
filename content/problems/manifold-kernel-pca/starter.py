import numpy as np


def kernel_pca_fit(K: np.ndarray, k: int) -> np.ndarray:
    """How much each training point counts for each of the first k axes, (N, k).

    K: (N, N).
    """
    ...


def kernel_pca_transform(K_new: np.ndarray, K: np.ndarray, a: np.ndarray) -> np.ndarray:
    """The coordinates of new points, (M, k).

    K_new: (M, N), new with training points. K: (N, N). a: (N, k).
    """
    ...
