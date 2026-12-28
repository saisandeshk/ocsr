from typing import Callable

import numpy as np

from _load import load_solution

Module = load_solution("dl-training-module-base-class").Module
linear_forward = load_solution("dl-training-linear-forward").linear_forward


class LazyLinear(Module):
    """A linear layer that learns the number of its inputs from the first one."""

    def __init__(
        self,
        out_features: int,
        weight_init: Callable | None = None,
        bias_init: Callable | None = None,
    ):
        """Creates no weights yet.

        weight_init(in_features, out_features) returns (out_features, in_features),
        bias_init(out_features) returns (out_features,).
        Where one is missing, the layer starts with zeros.
        """
        ...

    def forward(self, x: np.ndarray) -> np.ndarray:
        """x: (..., in_features).

        The result: (..., out_features). The first call creates weight and bias.
        """
        ...
