import numpy as np


def _centered(K_new: np.ndarray, K: np.ndarray) -> np.ndarray:
    """The kernel of new points, (M, N), as if the training points lay around 0
    in the large space."""
    return K_new - K_new.mean(axis=1, keepdims=True) - K.mean(axis=0) + K.mean()


def kernel_pca_fit(K: np.ndarray, k: int) -> np.ndarray:
    """How much each training point counts for each of the first k axes, (N, k).

    K: (N, N).
    """
    values, vectors = np.linalg.eigh(_centered(K, K))
    return vectors[:, ::-1][:, :k] / np.sqrt(values[::-1][:k])


def kernel_pca_transform(K_new: np.ndarray, K: np.ndarray, a: np.ndarray) -> np.ndarray:
    """The coordinates of new points, (M, k).

    K_new: (M, N), new with training points. K: (N, N). a: (N, k).
    """
    return _centered(K_new, K) @ a
