import numpy as np


def shifted_targets(ids: np.ndarray, heads: int, ignore: int = -100) -> np.ndarray:
    """What each output layer has to predict, (heads, B, T).
    Layer k looks k + 1 places ahead.

    ids: (B, T). Where the text has ended, the target is `ignore`.
    """
    targets = np.full((heads, *ids.shape), ignore)
    for k in range(heads):
        targets[k, :, : -(k + 1)] = ids[:, k + 1 :]
    return targets


def multi_token_loss(
    logits: np.ndarray, ids: np.ndarray, weights: list[float]
) -> float:
    """The mean cross-entropy of each output layer, times its weight, added up.

    logits: (heads, B, T, V).
    """
    logp = logits - np.logaddexp.reduce(logits, axis=-1, keepdims=True)
    total = 0.0
    for k, weight in enumerate(weights):
        wanted = ids[:, k + 1 :, None]
        total -= (
            weight * np.take_along_axis(logp[k, :, : -(k + 1)], wanted, axis=-1).mean()
        )
    return float(total)
