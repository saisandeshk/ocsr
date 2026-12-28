import numpy as np


def smooth_labels(
    one_hot: np.ndarray, smoothing: float, num_classes: int
) -> np.ndarray:
    """The labels with a share of the probability spread evenly over all classes.

    Both: (..., num_classes).
    """
    return (1 - smoothing) * one_hot + smoothing / num_classes


def smoothed_loss(logits: np.ndarray, labels: np.ndarray, smoothing: float) -> float:
    """The mean cross-entropy with smoothed labels.

    logits: (N, num_classes). labels: (N,), whole numbers.
    """
    num_classes = logits.shape[1]
    targets = smooth_labels(np.eye(num_classes)[labels], smoothing, num_classes)
    shifted = logits - logits.max(axis=1, keepdims=True)  # no exponent is above 0
    log_p = shifted - np.log(np.exp(shifted).sum(axis=1, keepdims=True))
    return float(-(targets * log_p).sum(axis=1).mean())
