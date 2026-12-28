import numpy as np


def response_mask(prompt_lens: np.ndarray, seq_lens: np.ndarray, T: int) -> np.ndarray:
    """True for the words of the answers.

    prompt_lens, seq_lens: (B,). Result: (B, T).
    """
    ...


def sft_loss(
    logits: np.ndarray,
    token_ids: np.ndarray,
    prompt_lens: np.ndarray,
    seq_lens: np.ndarray,
) -> float:
    """The mean cross entropy over all answer words.

    logits: (B, T, V), at t for the word at t + 1. token_ids: (B, T).
    """
    ...
