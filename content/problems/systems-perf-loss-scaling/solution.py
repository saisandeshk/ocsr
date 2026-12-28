import numpy as np


def scale_loss(loss: float, scale: float) -> float:
    """The loss times the scale."""
    return loss * scale


def has_inf_or_nan(gradients: list[np.ndarray]) -> bool:
    """True if any number in any of the arrays is infinite or nan."""
    return not all(np.isfinite(g).all() for g in gradients)


def unscale_gradients(gradients: list[np.ndarray], scale: float) -> list[np.ndarray]:
    """The gradients divided by the scale, in float32 or better."""
    return [g.astype(np.result_type(g, np.float32)) / scale for g in gradients]


def next_scale(
    scale: float, good_steps: int, overflowed: bool, growth_interval: int = 2000
) -> tuple[float, int]:
    """The scale for the next step, and how many steps in a row have gone well."""
    if overflowed:
        return scale / 2, 0
    if good_steps + 1 == growth_interval:
        return scale * 2, 0
    return scale, good_steps + 1
