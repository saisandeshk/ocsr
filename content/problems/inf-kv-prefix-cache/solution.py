import hashlib


def digest(before: str, tokens: list[int]) -> str:
    return hashlib.sha256(f"{before}|{','.join(map(str, tokens))}".encode()).hexdigest()


def block_keys(tokens: list[int], block_size: int) -> list[str]:
    """A key for each full block, which stands for all tokens up to its end."""
    keys, before = [], ""
    for end in range(block_size, len(tokens) + 1, block_size):
        before = digest(before, tokens[end - block_size : end])
        keys.append(before)
    return keys


def tokens_to_compute(requests: list[list[int]], block_size: int) -> list[int]:
    """How many tokens of each request are not found in what the earlier
    ones have left."""
    known, out = set(), []
    for tokens in requests:
        keys = block_keys(tokens, block_size)
        most = (len(tokens) - 1) // block_size  # the last token is always computed
        reused = 0
        while reused < most and keys[reused] in known:
            reused += 1
        out.append(len(tokens) - reused * block_size)
        known.update(keys)
    return out
