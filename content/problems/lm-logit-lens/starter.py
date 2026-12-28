import numpy as np

from _load import load_solution

rmsnorm_forward = load_solution("txf-block-rmsnorm").rmsnorm_forward


def logit_lens(
    resid: np.ndarray, W_U: np.ndarray, norm_weight: np.ndarray, eps: float = 1e-6
) -> np.ndarray:
    """The logits of every layer.

    resid (L, d), W_U (d, V), norm_weight (d,). Returns (L, V).
    """
    ...


def target_rank_by_layer(logits: np.ndarray, target: int) -> np.ndarray:
    """How many words are ahead of the target in each layer.

    logits (L, V). Returns integers (L,).
    """
    ...


def settled_at(logits: np.ndarray) -> int:
    """The first layer from which on the top word stays the one of the last layer.

    logits (L, V).
    """
    ...
