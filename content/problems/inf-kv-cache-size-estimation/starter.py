def kv_cache_bytes(
    layers: int, kv_heads: int, head_dim: int, seq_len: int, batch: int, itemsize: int
) -> int:
    """The size of all keys and values, in bytes."""
    ...


def max_batch(
    free_bytes: int,
    layers: int,
    kv_heads: int,
    head_dim: int,
    seq_len: int,
    itemsize: int,
) -> int:
    """How many requests of seq_len words fit."""
    ...


def max_seq_len(
    free_bytes: int,
    layers: int,
    kv_heads: int,
    head_dim: int,
    batch: int,
    itemsize: int,
) -> int:
    """How many words each of batch requests can have."""
    ...
