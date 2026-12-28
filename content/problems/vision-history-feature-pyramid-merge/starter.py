import numpy as np

from _load import load_solution

pointwise_conv = load_solution("vision-modern-pointwise-conv").pointwise_conv


def nearest_upsample_2x(x: np.ndarray) -> np.ndarray:
    """Every pixel of the maps, (C, H, W), as a square of four: (C, 2H, 2W)."""
    ...


def fpn_merge(
    higher_res: np.ndarray, lower_res: np.ndarray, lateral_kernel: np.ndarray
) -> np.ndarray:
    """Large maps, (C_in, 2H, 2W), brought to D channels,
    plus the small ones, (D, H, W), made twice as large."""
    ...


def pyramid(
    stages: list[np.ndarray], lateral_kernels: list[np.ndarray]
) -> list[np.ndarray]:
    """The merged maps of all stages, from large to small, each with D channels."""
    ...
