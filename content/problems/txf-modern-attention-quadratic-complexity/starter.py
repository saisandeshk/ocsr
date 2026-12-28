import math


def attention_compute_cost(seq_len: int, d_model: int) -> int:
    """The operations for the scores of all pairs: (T, d) times (d, T)."""
    ...


def ffn_compute_cost(seq_len: int, d_model: int, d_ff: int) -> int:
    """The operations for the first product of the feed-forward layer: (T, d)
    times (d, d_ff)."""
    ...


def attention_memory_elements(seq_len: int, num_heads: int) -> int:
    """How many weights there are: (num_heads, T, T)."""
    ...


def longest_context(memory: int, num_heads: int, bytes_per_number: int) -> int:
    """The largest T for which the weights of all heads fit into so many bytes."""
    ...
