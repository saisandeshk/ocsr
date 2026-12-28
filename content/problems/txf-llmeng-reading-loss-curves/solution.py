import numpy as np


def diagnose(train: np.ndarray, val: np.ndarray, classes: int) -> str:
    """ "broken", "dead", "overfitting", "still learning" or "finished",
    from the losses per epoch, (E,) each."""
    blind = np.log(classes)
    if (
        not (np.isfinite(train).all() and np.isfinite(val).all())
        or train[-1] > 1.5 * blind
    ):
        return "broken"
    if abs(train[-1] - blind) <= 0.02 * blind:
        return "dead"
    if val[-1] > 1.1 * val.min():
        return "overfitting"
    q = len(val) // 4
    if val[-q:].mean() < 0.98 * val[-2 * q : -q].mean():
        return "still learning"
    return "finished"
