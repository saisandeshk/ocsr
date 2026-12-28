import numpy as np


def measure_judge(judge: np.ndarray, human: np.ndarray) -> tuple[float, float]:
    """Sensitivity and specificity of the judge, if the people are right.

    judge, human: (N,), booleans.
    """
    ...


def true_share(said_right: float, sensitivity: float, specificity: float) -> float:
    """The share of right answers behind the share that the judge calls
    right, from 0 to 1."""
    ...
