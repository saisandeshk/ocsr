import numpy as np

from _load import load_solution

conv2d_single_filter = load_solution("vision-conv-single-filter").conv2d_single_filter


def conv2d_with_padding(
    image: np.ndarray, kernel: np.ndarray, padding: str = "valid"
) -> np.ndarray:
    """The convolution without a frame ("valid"),
    or with zeros around it so that the size stays ("same").

    image: (H, W). kernel: (kH, kW).
    """
    ...
