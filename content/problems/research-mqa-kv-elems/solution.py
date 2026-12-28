import math


def cache_bytes(layers: list[dict], tokens: int, head_dim: int, itemsize: int) -> int:
    """The bytes of all keys and values for a text with so many tokens."""
    kept = sum(
        layer["kv_heads"] * min(tokens, layer.get("window", tokens))
        for layer in layers
        if "kv_heads" in layer
    )
    return 2 * kept * head_dim * itemsize


def longest_text(
    layers: list[dict], memory: float, head_dim: int, itemsize: int
) -> int | float:
    """The largest number of tokens whose cache fits into the memory,
    or math.inf if any length does."""
    fits = lambda tokens: cache_bytes(layers, tokens, head_dim, itemsize) <= memory
    own = [layer for layer in layers if "kv_heads" in layer]
    if all("window" in layer for layer in own) and fits(
        max(layer["window"] for layer in own)
    ):
        return math.inf
    high = 1
    while fits(high):
        high *= 2
    low = high // 2
    while high - low > 1:
        middle = (low + high) // 2
        low, high = (middle, high) if fits(middle) else (low, middle)
    return low
