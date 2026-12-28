import numpy as np


def goal(scores: np.ndarray, rewards: np.ndarray, beta: float) -> float:
    """The expected reward of a model with these scores, plus beta times its entropy."""
    logp = log_softmax(scores)
    return float(np.exp(logp) @ (rewards - beta * logp))


def gradient(scores: np.ndarray, rewards: np.ndarray, beta: float) -> np.ndarray:
    """The derivative of the goal with respect to each score, (K,)."""
    logp = log_softmax(scores)
    p, worth = np.exp(logp), rewards - beta * logp
    return p * (worth - p @ worth)


def log_softmax(scores: np.ndarray) -> np.ndarray:
    shifted = scores - scores.max()
    return shifted - np.log(np.exp(shifted).sum())
