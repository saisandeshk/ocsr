import numpy as np

from _load import load_solution

conv2d_single_filter = load_solution("vision-conv-single-filter").conv2d_single_filter


def stack(image: np.ndarray, kernels: list[np.ndarray], relu: bool) -> np.ndarray:
    """The image, (H, W), after one filter after the other,
    each followed by a ReLU if asked for."""
    ...


def merge(kernels: list[np.ndarray]) -> np.ndarray:
    """The one filter that does the same as all of them in a row, without a ReLU."""
    ...
