import hashlib
from itertools import takewhile


def block_hashes(tokens: list[int], block_size: int) -> list[str]:
    """One hash per full block. Each covers everything from the first token to the end of its block."""
    hashes, last = [], "SEED"
    for end in range(block_size, len(tokens) + 1, block_size):
        block = ",".join(map(str, tokens[end - block_size : end]))
        last = hashlib.sha256(f"{last}|{block}".encode()).hexdigest()
        hashes.append(last)
    return hashes


def prefix_cache_lookup(tokens: list[int], block_size: int, cache_store: list[str]) -> dict:
    """How much of the beginning is known, what has to be computed, and the store afterwards."""
    known, hashes = set(cache_store), block_hashes(tokens, block_size)
    blocks = len(list(takewhile(known.__contains__, hashes)))
    return {
        "blocks_reused": blocks,
        "reused_tokens": blocks * block_size,
        "tokens_to_prefill": tokens[blocks * block_size :],
        "updated_cache_store": sorted(known.union(hashes)),
    }
