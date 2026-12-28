import numpy as np


def response_mask(prompt_lens: np.ndarray, seq_lens: np.ndarray, T: int) -> np.ndarray:
    """True for the words of the answers.

    prompt_lens, seq_lens: (B,). Result: (B, T).
    """
    t = np.arange(T)
    return (t >= np.asarray(prompt_lens)[:, None]) & (t < np.asarray(seq_lens)[:, None])


def sft_loss(
    logits: np.ndarray,
    token_ids: np.ndarray,
    prompt_lens: np.ndarray,
    seq_lens: np.ndarray,
) -> float:
    """The mean cross entropy over all answer words.

    logits: (B, T, V), at t for the word at t + 1. token_ids: (B, T).
    """
    targets = token_ids[:, 1:, None]
    counts = response_mask(prompt_lens, seq_lens, token_ids.shape[1])[:, 1:]

    z = logits[:, :-1] - logits[:, :-1].max(axis=-1, keepdims=True)
    logp = np.take_along_axis(z, targets, axis=-1)[..., 0] - np.log(
        np.exp(z).sum(axis=-1)
    )
    return float(-logp[counts].mean())
