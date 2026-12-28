import numpy as np


def ns_step(
    v: np.ndarray, u: np.ndarray, U_neg: np.ndarray, rate: float
) -> tuple[float, np.ndarray, np.ndarray, np.ndarray]:
    """The loss before the step, and the new vectors v, (D,), u, (D,),
    and U_neg, (k, D)."""
    ...
