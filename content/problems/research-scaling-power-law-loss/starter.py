import numpy as np


def loss(
    weights: float | np.ndarray, critical: float = 8.8e13, alpha: float = 0.076
) -> float | np.ndarray:
    """The loss of models with so many weights, according to the power law."""
    ...


def weights_for(target: float, critical: float = 8.8e13, alpha: float = 0.076) -> float:
    """The number of weights with which a model reaches this loss."""
    ...


def growth(share: float, alpha: float = 0.076) -> float:
    """By which factor a model has to grow for its loss to fall to this share."""
    ...
