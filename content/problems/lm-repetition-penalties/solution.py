import numpy as np


def apply_penalties(
    logits: np.ndarray,
    generated_ids: list[int],
    rep: float = 1.0,
    freq: float = 0.0,
    pres: float = 0.0,
) -> np.ndarray:
    """The scores with a penalty on every token that was written already.

    logits: (V,). generated_ids: the tokens so far, any number of them. Returns (V,).
    """
    counts = np.bincount(np.asarray(generated_ids, dtype=int), minlength=len(logits))
    written = counts > 0
    out = np.where(written & (logits > 0), logits / rep, logits)
    out = np.where(written & (logits < 0), logits * rep, out)
    return out - freq * counts - pres * written
