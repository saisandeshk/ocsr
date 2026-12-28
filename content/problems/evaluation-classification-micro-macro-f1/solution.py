import numpy as np


def averages(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    """The micro, macro and weighted F1 and the balanced accuracy.

    Both arrays (N,), with labels of any kind.
    """
    classes = np.union1d(y_true, y_pred)[:, None]
    is_k, says_k = y_true == classes, y_pred == classes
    hits, true, said = (is_k & says_k).sum(axis=1), is_k.sum(axis=1), says_k.sum(axis=1)
    f1 = 2 * hits / (true + said)  # what is true or said adds up to 2 TP + FP + FN
    there = true > 0
    return {
        "micro": float(2 * hits.sum() / (true.sum() + said.sum())),
        "macro": float(f1.mean()),
        "weighted": float((f1 * true).sum() / true.sum()),
        "balanced": float((hits[there] / true[there]).mean()),
    }
