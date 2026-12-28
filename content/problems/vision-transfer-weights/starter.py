import numpy as np


def take_over(
    source: dict[str, np.ndarray], target: dict[str, np.ndarray], least: float = 0.5
) -> tuple[dict[str, np.ndarray], dict[str, list[str]]]:
    """The weights of target, with those from source where name and shape fit,
    and a report of what was done.

    The report has the sorted lists taken, other_shape, not_in_source and unused.
    ValueError if too little fits.
    """
    ...
