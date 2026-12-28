import numpy as np

from _load import load_solution

build_causal_mask = load_solution("seq-attention-causal-mask").build_causal_mask


def compute_alibi_slopes(num_heads: int) -> np.ndarray:
    """What each head pays for one step of distance, the steepest first.

    (num_heads,).
    """
    ...


def compute_alibi_bias(seq_len: int, num_heads: int) -> np.ndarray:
    """Minus slope times distance, for each head and each pair of words.

    (num_heads, seq_len, seq_len).
    """
    ...


def alibi_causal_mask(seq_len: int, num_heads: int) -> np.ndarray:
    """The bias, with -inf for every later word. (num_heads, seq_len, seq_len)."""
    ...
