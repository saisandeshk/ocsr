import numpy as np


def gaussian_kernel(size: int, sigma: float) -> np.ndarray:
    """The weights of a bell curve, (size,), with the sum 1. size is odd."""
    w = np.exp(-((np.arange(size) - size // 2) ** 2) / (2 * sigma**2))
    return w / w.sum()


def gaussian_blur(img: np.ndarray, size: int, sigma: float) -> np.ndarray:
    """The picture, (H, W), blurred along its rows and then along its columns."""
    w = gaussian_kernel(size, sigma)
    return _blur_rows(_blur_rows(img, w).T, w).T


def _blur_rows(img, w):
    r, W = len(w) // 2, img.shape[1]
    padded = np.pad(img, ((0, 0), (r, r)), mode="edge")
    return sum(w[k] * padded[:, k : k + W] for k in range(len(w)))
