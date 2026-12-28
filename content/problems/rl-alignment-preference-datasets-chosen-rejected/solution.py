import numpy as np


def build_preference_pair(
    prompt_ids: list[int], chosen_ids: list[int], rejected_ids: list[int]
) -> dict:
    """The question followed by each of the two answers,
    and the length of the question."""
    return {
        "prompt_len": len(prompt_ids),
        "chosen": np.array([*prompt_ids, *chosen_ids], dtype=int),
        "rejected": np.array([*prompt_ids, *rejected_ids], dtype=int),
    }


def collate_pairs(pairs: list[dict], pad_id: int) -> tuple[np.ndarray, np.ndarray]:
    """All chosen sequences, then all rejected ones, filled up at the end.

    Returns input_ids and response_mask, both (2 * N, T).
    The mask is True for the words of the answers.
    """
    rows = [
        (pair[kind], pair["prompt_len"])
        for kind in ("chosen", "rejected")
        for pair in pairs
    ]
    shape = len(rows), max(len(words) for words, _ in rows)
    input_ids, response_mask = np.full(shape, pad_id), np.zeros(shape, dtype=bool)
    for i, (words, prompt_len) in enumerate(rows):
        input_ids[i, : len(words)] = words
        response_mask[i, prompt_len : len(words)] = True
    return input_ids, response_mask


def answer_logprobs(
    logits: np.ndarray, input_ids: np.ndarray, response_mask: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """How likely the model finds each answer, as logarithms.

    logits: (2 * N, T, V). Returns chosen, rejected: (N,).
    """
    z = logits[:, :-1] - logits[:, :-1].max(axis=-1, keepdims=True)
    picked = np.take_along_axis(z, input_ids[:, 1:, None], axis=-1)[..., 0]
    logp = picked - np.log(np.exp(z).sum(axis=-1))
    chosen, rejected = np.split((logp * response_mask[:, 1:]).sum(axis=1), 2)
    return chosen, rejected
