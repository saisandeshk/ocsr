import hashlib


def digest(before: str, tokens: list[int]) -> str:
    return hashlib.sha256(f"{before}|{','.join(map(str, tokens))}".encode()).hexdigest()


def block_keys(tokens: list[int], block_size: int) -> list[str]:
    """A key for each full block, which stands for all tokens up to its end."""
    ...


def tokens_to_compute(requests: list[list[int]], block_size: int) -> list[int]:
    """How many tokens of each request are not found in what the earlier
    ones have left."""
    ...
