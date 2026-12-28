import numpy as np


def confusion_matrix(
    pred: np.ndarray, target: np.ndarray, n_classes: int
) -> np.ndarray:
    """How often each true class (rows) was given each class (columns), (K, K).

    Target 255 is left out.
    """
    ...


def mean_iou(conf: np.ndarray) -> tuple[float, np.ndarray]:
    """The mean IoU of all classes that occur, and the IoU of each class, (K,),
    nan where there is none."""
    ...
