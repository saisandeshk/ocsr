import numpy as np


def goal(scores: np.ndarray, rewards: np.ndarray, beta: float) -> float:
    """The expected reward of a model with these scores, plus beta times its entropy."""
    ...


def gradient(scores: np.ndarray, rewards: np.ndarray, beta: float) -> np.ndarray:
    """The derivative of the goal with respect to each score, (K,)."""
    ...
