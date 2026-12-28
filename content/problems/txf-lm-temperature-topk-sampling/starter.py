import numpy as np

from _load import load_solution

softmax_last_axis = load_solution("seq-attention-softmax-last-axis").softmax_last_axis


def scale_and_filter_logits(
    logits: np.ndarray, temperature: float, top_k: int | None
) -> np.ndarray:
    """The scores (..., V) divided by the temperature,
    and -inf for all but the best top_k of each row."""
    ...


def sample_next_tokens(
    logits: np.ndarray, temperature: float, top_k: int | None, rng: np.random.Generator
) -> np.ndarray:
    """One word for each text, drawn by its probability among the best top_k.

    logits: (B, V). Returns (B,).
    """
    ...
