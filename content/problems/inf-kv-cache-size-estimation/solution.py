def kv_cache_bytes(
    layers: int, kv_heads: int, head_dim: int, seq_len: int, batch: int, itemsize: int
) -> int:
    """The size of all keys and values, in bytes."""
    return 2 * layers * kv_heads * head_dim * seq_len * batch * itemsize


def max_batch(
    free_bytes: int,
    layers: int,
    kv_heads: int,
    head_dim: int,
    seq_len: int,
    itemsize: int,
) -> int:
    """How many requests of seq_len words fit."""
    return free_bytes // kv_cache_bytes(
        layers, kv_heads, head_dim, seq_len, 1, itemsize
    )


def max_seq_len(
    free_bytes: int,
    layers: int,
    kv_heads: int,
    head_dim: int,
    batch: int,
    itemsize: int,
) -> int:
    """How many words each of batch requests can have."""
    return free_bytes // kv_cache_bytes(layers, kv_heads, head_dim, 1, batch, itemsize)
