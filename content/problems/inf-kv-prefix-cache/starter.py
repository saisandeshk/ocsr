import hashlib
from itertools import takewhile


def block_hashes(tokens: list[int], block_size: int) -> list[str]:
    """One hash per full block. Each covers everything from the first token to the end of its block."""
    ...


def prefix_cache_lookup(tokens: list[int], block_size: int, cache_store: list[str]) -> dict:
    """How much of the beginning is known, what has to be computed, and the store afterwards."""
    ...
