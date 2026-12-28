import numpy as np

from _load import load_solution

softmax_last_axis = load_solution("seq-attention-softmax-last-axis").softmax_last_axis


def scale_and_filter_logits(
    logits: np.ndarray, temperature: float, top_k: int | None
) -> np.ndarray:
    """The scores (..., V) divided by the temperature,
    and -inf for all but the best top_k of each row."""
    scaled = logits / temperature
    if top_k is None or top_k >= scaled.shape[-1]:
        return scaled
    border = np.partition(scaled, -top_k, axis=-1)[..., -top_k, None]
    return np.where(scaled >= border, scaled, -np.inf)


def sample_next_tokens(
    logits: np.ndarray, temperature: float, top_k: int | None, rng: np.random.Generator
) -> np.ndarray:
    """One word for each text, drawn by its probability among the best top_k.

    logits: (B, V). Returns (B,).
    """
    probs = softmax_last_axis(scale_and_filter_logits(logits, temperature, top_k))
    sums = np.cumsum(probs, axis=1)
    u = rng.random(len(logits))[:, None] * sums[:, -1:]
    return np.argmax(sums > u, axis=1)
