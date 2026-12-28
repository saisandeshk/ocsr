import numpy as np


def perplexity(logprobs: np.ndarray) -> float:
    """Among how many tokens the model hesitates on average.

    logprobs: that of each token of the text, (T,).
    """
    ...


def bits_per_byte(logprobs: np.ndarray, text: str) -> float:
    """How many bits the model needs for each byte of the text in UTF-8."""
    ...
