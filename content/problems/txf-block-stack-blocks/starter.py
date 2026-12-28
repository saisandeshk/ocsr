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
    ...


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
    ...
