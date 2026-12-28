def cache_bytes(
    kv_heads: int, layers: int, head_dim: int, tokens: int, itemsize: int = 2
) -> int:
    """The bytes of all keys and values of one conversation."""
    ...


def step_seconds(cache: float, batch: int, weights: float, bandwidth: float) -> float:
    """The time to write one token in each of `batch` conversations.

    cache, weights: bytes.
    """
    ...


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
    ...
