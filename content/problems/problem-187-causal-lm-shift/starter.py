import numpy as np


def shifted_targets(ids: np.ndarray, heads: int, ignore: int = -100) -> np.ndarray:
    """What each output layer has to predict, (heads, B, T).
    Layer k looks k + 1 places ahead.

    ids: (B, T). Where the text has ended, the target is `ignore`.
    """
    ...


def multi_token_loss(
    logits: np.ndarray, ids: np.ndarray, weights: list[float]
) -> float:
    """The mean cross-entropy of each output layer, times its weight, added up.

    logits: (heads, B, T, V).
    """
    ...
