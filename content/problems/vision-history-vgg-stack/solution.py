import numpy as np

from _load import load_solution

conv2d_single_filter = load_solution("vision-conv-single-filter").conv2d_single_filter


def stack(image: np.ndarray, kernels: list[np.ndarray], relu: bool) -> np.ndarray:
    """The image, (H, W), after one filter after the other,
    each followed by a ReLU if asked for."""
    for kernel in kernels:
        image = conv2d_single_filter(image, kernel)
        if relu:
            image = np.maximum(image, 0)
    return image


def merge(kernels: list[np.ndarray]) -> np.ndarray:
    """The one filter that does the same as all of them in a row, without a ReLU."""
    merged, *others = kernels
    for kernel in others:
        (h, w), (kh, kw) = merged.shape, kernel.shape
        larger = np.zeros((h + kh - 1, w + kw - 1))
        for p, q in np.ndindex(h, w):
            larger[p : p + kh, q : q + kw] += merged[p, q] * kernel
        merged = larger
    return merged
