import numpy as np


def mse_loss(
    input: np.ndarray, target: np.ndarray, reduction: str = "mean"
) -> float | np.ndarray:
    """The squared errors of the predictions: their mean, their sum,
    or with "none" all of them.

    input, target: any shape, but the same one.
    """
    if input.shape != target.shape:
        raise ValueError(
            f"The predictions have the shape {input.shape}, the targets {target.shape}."
        )
    errors = (input - target) ** 2
    if reduction == "none":
        return errors
    if reduction == "mean":
        return float(errors.mean())
    if reduction == "sum":
        return float(errors.sum())
    raise ValueError(
        f'reduction is "{reduction}", and can only be "mean", "sum" or "none".'
    )
