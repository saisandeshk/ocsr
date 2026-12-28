import numpy as np


def ipo_loss(
    pi_chosen: np.ndarray,
    pi_rejected: np.ndarray,
    ref_chosen: np.ndarray,
    ref_rejected: np.ndarray,
    tau: float,
) -> float:
    """The mean squared error of the distance between both answers from its target,
    1 / (2 tau). Arrays (N,)."""
    h = (pi_chosen - ref_chosen) - (pi_rejected - ref_rejected)
    return float(((h - 1 / (2 * tau)) ** 2).mean())


def simpo_loss(
    pi_chosen: np.ndarray,
    pi_rejected: np.ndarray,
    len_chosen: np.ndarray,
    len_rejected: np.ndarray,
    beta: float,
    gamma: float,
) -> float:
    """The chosen answer has to win by gamma, by its mean log-probability per word.

    Arrays (N,).
    """
    z = beta * (pi_chosen / len_chosen - pi_rejected / len_rejected) - gamma
    return float(np.logaddexp(0, -z).mean())
