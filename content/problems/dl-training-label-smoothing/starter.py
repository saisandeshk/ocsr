import numpy as np


def smooth_labels(
    one_hot: np.ndarray, smoothing: float, num_classes: int
) -> np.ndarray:
    """The labels with a share of the probability spread evenly over all classes.

    Both: (..., num_classes).
    """
    ...


def smoothed_loss(logits: np.ndarray, labels: np.ndarray, smoothing: float) -> float:
    """The mean cross-entropy with smoothed labels.

    logits: (N, num_classes). labels: (N,), whole numbers.
    """
    ...
