import numpy as np


def scale_logits_before_softmax(logits: np.ndarray, d_model: int) -> np.ndarray:
    """The scores divided by the root of d_model."""
    ...


def effective_choices(logits: np.ndarray) -> np.ndarray:
    """Between how many words the softmax hesitates: e to the power of its entropy.

    (..., V) gives (...).
    """
    ...
