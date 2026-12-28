import numpy as np


def measure_judge(judge: np.ndarray, human: np.ndarray) -> tuple[float, float]:
    """Sensitivity and specificity of the judge, if the people are right.

    judge, human: (N,), booleans.
    """
    return float(judge[human].mean()), float((~judge[~human]).mean())


def true_share(said_right: float, sensitivity: float, specificity: float) -> float:
    """The share of right answers behind the share that the judge calls
    right, from 0 to 1."""
    slope = sensitivity + specificity - 1
    if slope <= 0:
        raise ValueError(
            "a judge that is no better than a coin says nothing about the truth"
        )
    return min(max((said_right - (1 - specificity)) / slope, 0.0), 1.0)
