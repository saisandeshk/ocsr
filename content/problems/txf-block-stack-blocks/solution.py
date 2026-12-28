import math

import numpy as np

from _load import load_solution

transformer_block_forward = load_solution(
    "txf-block-assemble-full-block"
).transformer_block_forward


def init_blocks(
    rng: np.random.Generator,
    num_layers: int,
    d_model: int,
    d_ff: int,
    std: float = 0.02,
) -> list[dict]:
    """The first weights of a stack, a dictionary for each block,
    with the names of transformer_block_forward."""
    small = std / math.sqrt(2 * num_layers)  # every block adds two terms to the vectors
    return [
        dict(
            weight_o=rng.normal(0, small, size=(d_model, d_model)),
            bias_o=np.zeros(d_model),
            ffn_weight1=rng.normal(0, std, size=(d_ff, d_model)),
            ffn_bias1=np.zeros(d_ff),
            ffn_weight2=rng.normal(0, small, size=(d_model, d_ff)),
            ffn_bias2=np.zeros(d_model),
            gamma1=np.ones(d_model),
            beta1=np.zeros(d_model),
            gamma2=np.ones(d_model),
            beta2=np.zeros(d_model),
        )
        for _ in range(num_layers)
    ]


def stack_transformer_blocks(
    x: np.ndarray,
    num_heads: int,
    blocks_params: list[dict],
    mask: np.ndarray | None = None,
    eps: float = 1e-5,
) -> np.ndarray:
    """Sends x through one block after another.

    x, result: (B, T, d). blocks_params: a dictionary for each block.
    """
    for params in blocks_params:
        x = transformer_block_forward(x, num_heads, mask=mask, eps=eps, **params)
    return x
