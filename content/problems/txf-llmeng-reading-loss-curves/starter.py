import numpy as np


def diagnose(train: np.ndarray, val: np.ndarray, classes: int) -> str:
    """"broken", "dead", "overfitting", "still learning" or "finished",
    from the losses per epoch, (E,) each."""
    ...
