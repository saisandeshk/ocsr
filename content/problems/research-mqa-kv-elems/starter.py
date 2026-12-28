import math


def cache_bytes(layers: list[dict], tokens: int, head_dim: int, itemsize: int) -> int:
    """The bytes of all keys and values for a text with so many tokens."""
    ...


def longest_text(
    layers: list[dict], memory: float, head_dim: int, itemsize: int
) -> int | float:
    """The largest number of tokens whose cache fits into the memory,
    or math.inf if any length does."""
    ...
