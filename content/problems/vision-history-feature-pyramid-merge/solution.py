import numpy as np

from _load import load_solution

pointwise_conv = load_solution("vision-modern-pointwise-conv").pointwise_conv


def nearest_upsample_2x(x: np.ndarray) -> np.ndarray:
    """Every pixel of the maps, (C, H, W), as a square of four: (C, 2H, 2W)."""
    return x.repeat(2, axis=1).repeat(2, axis=2)


def fpn_merge(
    higher_res: np.ndarray, lower_res: np.ndarray, lateral_kernel: np.ndarray
) -> np.ndarray:
    """Large maps, (C_in, 2H, 2W), brought to D channels,
    plus the small ones, (D, H, W), made twice as large."""
    return pointwise_conv(higher_res, lateral_kernel) + nearest_upsample_2x(lower_res)


def pyramid(
    stages: list[np.ndarray], lateral_kernels: list[np.ndarray]
) -> list[np.ndarray]:
    """The merged maps of all stages, from large to small, each with D channels."""
    merged = [pointwise_conv(stages[-1], lateral_kernels[-1])]
    for stage, kernel in zip(stages[-2::-1], lateral_kernels[-2::-1]):
        merged.insert(0, fpn_merge(stage, merged[0], kernel))
    return merged
