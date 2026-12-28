import numpy as np


def judge_loss(
    real: np.ndarray, fake: np.ndarray
) -> tuple[float, np.ndarray, np.ndarray]:
    """The judge's loss for its scores of real, (N,), and forged pictures, (M,),
    and its slopes, (N,) and (M,)."""
    loss = _softplus(-real).mean() + _softplus(fake).mean()
    return float(loss), -_sigmoid(-real) / len(real), _sigmoid(fake) / len(fake)


def forger_loss(fake: np.ndarray, sure: bool = False) -> tuple[float, np.ndarray]:
    """The forger's loss for the judge's scores, (M,), and its slope, (M,).

    With `sure`, the one that saturates.
    """
    if sure:
        return float(-_softplus(fake).mean()), -_sigmoid(fake) / len(fake)
    return float(_softplus(-fake).mean()), -_sigmoid(-fake) / len(fake)


def _softplus(x):
    return np.logaddexp(0, x)


def _sigmoid(x):
    return np.exp(-_softplus(-x))
