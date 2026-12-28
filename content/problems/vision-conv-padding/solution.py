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
    if padding == "same":
        if any(k % 2 == 0 for k in kernel.shape):
            raise ValueError(
                f"a filter of the shape {kernel.shape} has no middle, "
                "so the frame cannot be even"
            )
        image = np.pad(image, [(k // 2, k // 2) for k in kernel.shape])
    elif padding != "valid":
        raise ValueError(f'padding is {padding!r}, and can be "valid" or "same"')
    return conv2d_single_filter(image, kernel)
