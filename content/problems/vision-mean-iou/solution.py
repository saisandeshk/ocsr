import numpy as np


def confusion_matrix(
    pred: np.ndarray, target: np.ndarray, n_classes: int
) -> np.ndarray:
    """How often each true class (rows) was given each class (columns), (K, K).

    Target 255 is left out.
    """
    labeled = target != 255
    pairs = target[labeled].astype(int) * n_classes + pred[labeled]
    return np.bincount(pairs, minlength=n_classes**2).reshape(n_classes, n_classes)


def mean_iou(conf: np.ndarray) -> tuple[float, np.ndarray]:
    """The mean IoU of all classes that occur, and the IoU of each class, (K,),
    nan where there is none."""
    both = np.diag(conf)
    either = conf.sum(axis=0) + conf.sum(axis=1) - both
    iou = np.full(len(conf), np.nan)
    iou[either > 0] = both[either > 0] / either[either > 0]
    return float(np.nanmean(iou)), iou
