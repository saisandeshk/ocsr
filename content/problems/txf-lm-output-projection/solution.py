import numpy as np


def output_projection(
    hidden_states: np.ndarray, output_weight: np.ndarray
) -> np.ndarray:
    """A score for every word at every position.

    hidden_states: (..., d). output_weight: (V, d). Returns (..., V).
    """
    return hidden_states @ output_weight.T


def last_token_logits(
    hidden_states: np.ndarray, lengths: np.ndarray, output_weight: np.ndarray
) -> np.ndarray:
    """The scores at the last real position of each text.

    hidden_states: (B, T, d). lengths: (B,). Returns (B, V).
    """
    last = hidden_states[np.arange(len(lengths)), lengths - 1]
    return output_projection(last, output_weight)
