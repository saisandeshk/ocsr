import numpy as np


def recalls(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    """For each class of y_true, (N,), the share of its cases
    that y_pred, (N,), has right."""
    return {
        c: float(np.mean(y_pred[y_true == c] == c))
        for c in sorted(set(y_true.tolist()))
    }


def accuracy_in(recall: dict, shares: dict) -> float:
    """The accuracy with these recalls among people with these shares of the classes."""
    return sum(share * recall[c] for c, share in shares.items())


def balanced_accuracy(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """The mean of the recalls of all classes that occur in y_true, (N,)."""
    recall = recalls(y_true, y_pred)
    return sum(recall.values()) / len(recall)
