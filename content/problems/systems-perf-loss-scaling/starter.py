import numpy as np


def scale_loss(loss: float, scale: float) -> float:
    """The loss times the scale."""
    ...


def has_inf_or_nan(gradients: list[np.ndarray]) -> bool:
    """True if any number in any of the arrays is infinite or nan."""
    ...


def unscale_gradients(gradients: list[np.ndarray], scale: float) -> list[np.ndarray]:
    """The gradients divided by the scale, in float32 or better."""
    ...


def next_scale(
    scale: float, good_steps: int, overflowed: bool, growth_interval: int = 2000
) -> tuple[float, int]:
    """The scale for the next step, and how many steps in a row have gone well."""
    ...
