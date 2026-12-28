from collections.abc import Callable

import numpy as np

from _load import load_solution

layer_norm_forward = load_solution("txf-block-layer-norm-forward").layer_norm_forward
residual_connection = load_solution("txf-block-residual-connection").residual_connection
feedforward_sublayer = load_solution(
    "txf-block-feedforward-sublayer"
).feedforward_sublayer
multi_head_attention = load_solution(
    "seq-attention-mha-concat-output-projection"
).multi_head_attention
transformer_block_forward = load_solution(
    "txf-block-assemble-full-block"
).transformer_block_forward


def post_norm_transformer_block_forward(
    x: np.ndarray,
    num_heads: int,
    weight_o: np.ndarray,
    bias_o: np.ndarray,
    ffn_weight1: np.ndarray,
    ffn_bias1: np.ndarray,
    ffn_weight2: np.ndarray,
    ffn_bias2: np.ndarray,
    gamma1: np.ndarray,
    beta1: np.ndarray,
    gamma2: np.ndarray,
    beta2: np.ndarray,
    mask: np.ndarray | None = None,
    eps: float = 1e-5,
) -> np.ndarray:
    """A block that normalizes after each addition.
    The arguments are those of transformer_block_forward.

    x, result: (B, T, d). mask: fits (B, num_heads, T, T), is added to the scores.
    """
    ...


def sizes_along_the_stack(
    block: Callable, x: np.ndarray, num_heads: int, blocks_params: list[dict]
) -> list[float]:
    """The root mean square of the vectors before the first block and after each one.

    x: (B, T, d).
    """
    ...
