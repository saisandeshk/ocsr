import numpy as np

from _load import load_solution

build_sliding_window_mask = load_solution(
    "txf-modern-sliding-window-attention"
).build_sliding_window_mask


def attention_sink_mask(
    seq_len: int, window_size: int, num_sink_tokens: int
) -> np.ndarray:
    """0 for the window of each position and for the first positions, -inf elsewhere.

    (seq_len, seq_len).
    """
    i, j = np.ogrid[:seq_len, :seq_len]
    is_sink = (j < num_sink_tokens) & (j <= i)
    return np.where(is_sink, 0, build_sliding_window_mask(seq_len, window_size))


def cache_positions(t: int, window_size: int, num_sink_tokens: int) -> np.ndarray:
    """The positions that t looks at, itself included, in ascending order."""
    sinks = np.arange(min(num_sink_tokens, t + 1))
    window = np.arange(max(num_sink_tokens, t + 1 - window_size), t + 1)
    return np.concatenate([sinks, window])
