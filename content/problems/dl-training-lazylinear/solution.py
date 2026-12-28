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
        super().__init__()
        self.out_features = out_features
        self.weight_init = weight_init or (
            lambda in_features, out_features: np.zeros((out_features, in_features))
        )
        self.bias_init = bias_init or np.zeros
        self.weight = self.bias = None

    def forward(self, x: np.ndarray) -> np.ndarray:
        """x: (..., in_features).

        The result: (..., out_features). The first call creates weight and bias.
        """
        if self.weight is None:
            self.weight = self.weight_init(x.shape[-1], self.out_features)
            self.bias = self.bias_init(self.out_features)
            self.register_parameter("weight", self.weight)
            self.register_parameter("bias", self.bias)
        return linear_forward(x, self.weight, self.bias)
