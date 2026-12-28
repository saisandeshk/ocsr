import numpy as np

from _load import load_solution

scaled_dot_product_attention = load_solution(
    "inf-attn-scaled-dot-product"
).scaled_dot_product_attention


def multi_head_latent_attention(
    X: np.ndarray,
    W_Q: np.ndarray,
    W_DKV: np.ndarray,
    W_UK: np.ndarray,
    W_UV: np.ndarray,
    W_O: np.ndarray,
    n_heads: int,
    mask: np.ndarray | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    """Attention whose keys and values come from a short vector for each word.

    X: (T, d). W_Q, W_O: (d, d). W_DKV: (d, r). W_UK, W_UV: (r, d).
    mask: (T, T), 1 where a word may look.
    Returns the output (T, d) and the latents (T, r).
    """
    T, d = X.shape

    def heads(x):  # (T, d) -> (H, T, d / H)
        return x.reshape(T, n_heads, d // n_heads).transpose(1, 0, 2)

    C = X @ W_DKV
    attended, _ = scaled_dot_product_attention(
        heads(X @ W_Q), heads(C @ W_UK), heads(C @ W_UV), mask
    )
    return attended.transpose(1, 0, 2).reshape(T, d) @ W_O, C


def attend_from_latents(
    x: np.ndarray,
    C: np.ndarray,
    W_Q: np.ndarray,
    W_UK: np.ndarray,
    W_UV: np.ndarray,
    W_O: np.ndarray,
    n_heads: int,
) -> np.ndarray:
    """The output for the newest word, without the keys and values of the others.

    x, result: (d,). C: (T, r), the latents of all words, that of x included.
    The matrices are those of the layer.
    """
    r, d = W_UK.shape
    w = d // n_heads
    q = (x @ W_Q).reshape(n_heads, w)
    down = np.einsum(
        "hw,rhw->hr", q, W_UK.reshape(r, n_heads, w)
    )  # each query, in the space of the latents

    scores = down @ C.T / np.sqrt(w)
    e = np.exp(scores - scores.max(axis=1, keepdims=True))
    mean = e / e.sum(axis=1, keepdims=True) @ C  # (H, r)

    return np.einsum("hr,rhw->hw", mean, W_UV.reshape(r, n_heads, w)).reshape(d) @ W_O
