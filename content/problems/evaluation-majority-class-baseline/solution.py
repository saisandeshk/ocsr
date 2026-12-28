import numpy as np


def baselines(y_train: np.ndarray, y_test: np.ndarray) -> dict[str, float]:
    """What is reached on the test labels without looking at any feature: "majority",
    "dice" and "log_loss".

    y_train: (N,), the labels from which the frequencies are known. y_test: (M,).
    """
    if not len(y_train) or not len(y_test):
        raise ValueError("Both sets need at least one label.")
    classes, counts = np.unique(y_train, return_counts=True)
    share = dict(zip(classes.tolist(), (counts / len(y_train)).tolist()))
    of_truth = np.array(
        [share.get(c, 0.0) for c in y_test.tolist()]
    )  # how frequent each true class was
    return {
        "majority": float(np.mean(y_test == classes[counts.argmax()])),
        "dice": float(of_truth.mean()),
        "log_loss": float(-np.log(np.maximum(of_truth, 1e-12)).mean()),
    }
