def kv_cache_bytes(layers: int, heads: int, d: int, seq: int, nbytes: int) -> int:
    """The bytes of the keys and values of one conversation with seq tokens.

    heads: those with keys and values of their own. d: the length of a key.
    nbytes: the bytes of a number.
    """
    return 2 * layers * heads * d * seq * nbytes


def longest_context(
    memory: int, batch: int, layers: int, heads: int, d: int, nbytes: int
) -> int:
    """How many tokens each of batch conversations can have,
    if memory bytes are free for all caches."""
    return memory // (batch * kv_cache_bytes(layers, heads, d, 1, nbytes))
