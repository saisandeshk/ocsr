import numpy as np


def scale_logits_before_softmax(logits: np.ndarray, d_model: int) -> np.ndarray:
    """The scores divided by the root of d_model."""
    return logits / np.sqrt(d_model)


def effective_choices(logits: np.ndarray) -> np.ndarray:
    """Between how many words the softmax hesitates: e to the power of its entropy.

    (..., V) gives (...).
    """
    z = logits - logits.max(axis=-1, keepdims=True)
    e = np.exp(z)
    total = e.sum(axis=-1, keepdims=True)
    log_p = np.where(np.isfinite(z), z, 0) - np.log(total)
    return np.exp(-(e / total * log_p).sum(axis=-1))
