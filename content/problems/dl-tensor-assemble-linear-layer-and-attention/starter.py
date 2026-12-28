import numpy as np


def init_linear_params(
    rng: np.random.Generator, in_features: int, out_features: int, device: str = "cpu"
) -> dict:
    """The parameters of a linear layer, {"W": record, "b": record},
    on this device and requiring a gradient.

    W: (in_features, out_features), normal with standard deviation
    sqrt(2 / in_features). b: (out_features,), zeros. Both are float32.
    """
    ...


def linear_forward(x: dict, params: dict) -> dict:
    """x W + b as a new record. x: (batch, in_features).
    The result: (batch, out_features).

    Raises a ValueError when the devices differ or the shapes do not fit.
    """
    ...
