import numpy as np


def past_mean(y: np.ndarray, window: int) -> np.ndarray:
    """At each place t the mean of the window values before t,
    and nan if there are fewer. y: (T,)."""
    ...
