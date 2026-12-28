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


def transformer_block_forward(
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
    """One block: attention and a feed-forward layer,
    each with its norm in front and added to what came in.

    x, result: (B, T, d). ffn_weight1: (h, d). ffn_weight2: (d, h).
    mask: fits (B, num_heads, T, T), is added.
    """
    normed = layer_norm_forward(x, gamma1, beta1, eps)
    attended, _ = multi_head_attention(
        normed, normed, normed, num_heads, weight_o, bias_o, mask=mask
    )
    x = residual_connection(x, attended)

    normed = layer_norm_forward(x, gamma2, beta2, eps)
    return residual_connection(
        x, feedforward_sublayer(normed, ffn_weight1, ffn_bias1, ffn_weight2, ffn_bias2)
    )
