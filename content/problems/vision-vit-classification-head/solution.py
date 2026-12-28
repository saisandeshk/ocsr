from typing import Literal

import numpy as np

from _load import load_solution

patch_embedding = load_solution("vision-vit-patch-embedding").patch_embedding
stack_transformer_blocks = load_solution(
    "txf-block-stack-blocks"
).stack_transformer_blocks
layer_norm_forward = load_solution("txf-block-layer-norm-forward").layer_norm_forward


def tokens(image: np.ndarray, params: dict) -> np.ndarray:
    """The class token and the patches of an image, (C, H, W),
    each with its position added: (1 + N, D)."""
    patches = patch_embedding(image, params["kernel"], params["bias"])
    return np.concatenate([params["cls"][None], patches]) + params["positions"]


def features(image: np.ndarray, num_heads: int, params: dict) -> np.ndarray:
    """The vectors after all blocks and the last layer norm, (1 + N, D)."""
    x = stack_transformer_blocks(
        tokens(image, params)[None], num_heads, params["blocks"]
    )[0]
    return layer_norm_forward(x, params["gamma"], params["beta"])


def classify(
    image: np.ndarray,
    num_heads: int,
    params: dict,
    pool: Literal["cls", "mean"] = "cls",
) -> np.ndarray:
    """The probability of each class, (K,), read from the class token or from the mean
    of the patches."""
    x = features(image, num_heads, params)
    summary = x[0] if pool == "cls" else x[1:].mean(axis=0)
    scores = params["head"] @ summary + params["head_bias"]
    e = np.exp(scores - scores.max())
    return e / e.sum()


# Ready to use:


def random_params(
    C: int, side: int, p: int, D: int, layers: int, classes: int, seed: int
) -> dict:
    """All weights of a small network for pictures of side by side pixels,
    drawn at random."""
    rng, h = np.random.default_rng(seed), 2 * D
    draw = lambda *shape: rng.normal(size=shape) / np.sqrt(shape[-1])
    block = lambda: {
        "weight_o": draw(D, D),
        "bias_o": np.zeros(D),
        "ffn_weight1": draw(h, D),
        "ffn_bias1": np.zeros(h),
        "ffn_weight2": draw(D, h),
        "ffn_bias2": np.zeros(D),
        "gamma1": np.ones(D),
        "beta1": np.zeros(D),
        "gamma2": np.ones(D),
        "beta2": np.zeros(D),
    }
    return {
        "kernel": rng.normal(size=(D, C, p, p)) / p,
        "bias": np.zeros(D),
        "cls": rng.normal(size=D),
        "positions": rng.normal(size=(1 + (side // p) ** 2, D)),
        "blocks": [block() for _ in range(layers)],
        "gamma": np.ones(D),
        "beta": np.zeros(D),
        "head": rng.normal(size=(classes, D)) / 4,
        "head_bias": np.zeros(classes),
    }
