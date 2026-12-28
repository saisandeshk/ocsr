import math


def attention_compute_cost(seq_len: int, d_model: int) -> int:
    """The operations for the scores of all pairs: (T, d) times (d, T)."""
    return 2 * seq_len**2 * d_model


def ffn_compute_cost(seq_len: int, d_model: int, d_ff: int) -> int:
    """The operations for the first product of the feed-forward layer: (T, d)
    times (d, d_ff)."""
    return 2 * seq_len * d_model * d_ff


def attention_memory_elements(seq_len: int, num_heads: int) -> int:
    """How many weights there are: (num_heads, T, T)."""
    return num_heads * seq_len**2


def longest_context(memory: int, num_heads: int, bytes_per_number: int) -> int:
    """The largest T for which the weights of all heads fit into so many bytes."""
    return math.isqrt(memory // (num_heads * bytes_per_number))
