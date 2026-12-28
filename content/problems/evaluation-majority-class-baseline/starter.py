import numpy as np


def baselines(y_train: np.ndarray, y_test: np.ndarray) -> dict[str, float]:
    """What is reached on the test labels without looking at any feature: "majority",
    "dice" and "log_loss".

    y_train: (N,), the labels from which the frequencies are known. y_test: (M,).
    """
    ...
