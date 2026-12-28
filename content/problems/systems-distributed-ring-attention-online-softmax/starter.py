import numpy as np

from _load import load_solution

empty_state = load_solution("research-fa2-deferred-normalization").empty_state
absorb = load_solution("research-fa2-deferred-normalization").absorb
finish = load_solution("research-fa2-deferred-normalization").finish


def block_at(rank: int, step: int, P: int) -> int:
    """The number of the block that a GPU uses in a step,
    if each passes its block to the next GPU after a step."""
    ...


def ring_attention(
    Qs: list[np.ndarray], Ks: list[np.ndarray], Vs: list[np.ndarray]
) -> list[np.ndarray]:
    """What the queries of each GPU get from the keys and values of all
    GPUs, (B_r, d_v) for GPU r.

    Qs[r]: (B_r, d). Ks[r]: (T_r, d). Vs[r]: (T_r, d_v). One entry for each GPU.
    """
    ...
