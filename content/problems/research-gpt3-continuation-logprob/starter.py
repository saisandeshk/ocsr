import numpy as np


def continuation_logprob(
    log_probs: np.ndarray, tokens: np.ndarray, start: int
) -> float:
    """log p(tokens[start:] | tokens[:start]).

    log_probs: (T, V), row t is for token t. tokens: (T,).
    """
    ...


def best_continuation(
    candidates: list[tuple[np.ndarray, np.ndarray]], start: int
) -> int:
    """The index of the pair (log_probs, tokens) whose answer has the highest
    mean per token."""
    ...
