def cache_bytes(
    kv_heads: int, layers: int, head_dim: int, tokens: int, itemsize: int = 2
) -> int:
    """The bytes of all keys and values of one conversation."""
    return 2 * kv_heads * layers * head_dim * tokens * itemsize


def step_seconds(cache: float, batch: int, weights: float, bandwidth: float) -> float:
    """The time to write one token in each of `batch` conversations.

    cache, weights: bytes.
    """
    return (weights + batch * cache) / bandwidth


def affordable(
    heads: int,
    layers: int,
    head_dim: int,
    tokens: int,
    batch: int,
    weights: float,
    memory: float,
    bandwidth: float,
    limit: float,
) -> int | None:
    """The largest number of heads for keys and values that divides `heads`
    and keeps both limits."""
    for k in range(heads, 0, -1):
        cache = cache_bytes(k, layers, head_dim, tokens)
        fits = weights + batch * cache <= memory
        if (
            heads % k == 0
            and fits
            and step_seconds(cache, batch, weights, bandwidth) <= limit
        ):
            return k
    return None
