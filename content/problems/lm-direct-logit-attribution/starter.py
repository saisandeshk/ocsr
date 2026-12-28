import numpy as np


def head_outputs(z: np.ndarray, W_O: np.ndarray, num_heads: int) -> np.ndarray:
    """What each head writes into the stream.

    z (H * d_head,), W_O (H * d_head, d). Returns (H, d).
    """
    ...


def direct_logit_attribution(
    components: np.ndarray, W_U: np.ndarray, correct: int, wrong: int, scale: float
) -> np.ndarray:
    """What each part adds to logit[correct] - logit[wrong].

    components (N, d), W_U (d, V). Returns (N,).
    """
    ...
