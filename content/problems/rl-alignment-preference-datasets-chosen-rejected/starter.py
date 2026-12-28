import numpy as np


def build_preference_pair(
    prompt_ids: list[int], chosen_ids: list[int], rejected_ids: list[int]
) -> dict:
    """The question followed by each of the two answers,
    and the length of the question."""
    ...


def collate_pairs(pairs: list[dict], pad_id: int) -> tuple[np.ndarray, np.ndarray]:
    """All chosen sequences, then all rejected ones, filled up at the end.

    Returns input_ids and response_mask, both (2 * N, T).
    The mask is True for the words of the answers.
    """
    ...


def answer_logprobs(
    logits: np.ndarray, input_ids: np.ndarray, response_mask: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """How likely the model finds each answer, as logarithms.

    logits: (2 * N, T, V). Returns chosen, rejected: (N,).
    """
    ...
