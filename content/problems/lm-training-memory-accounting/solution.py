def kept_bytes(tokens: int, layers: int, width: int, hidden: int) -> int:
    """The bytes of all intermediate results that the way back needs,
    for a batch with so many tokens."""
    return 2 * tokens * layers * (6 * width + 2 * hidden)


def training_memory(
    weights: float, tokens: int, layers: int, width: int, hidden: int
) -> dict[str, float]:
    """The bytes for "weights", "gradients", "optimizer" and "kept"."""
    return {
        "weights": 4 * weights,
        "gradients": 4 * weights,
        "optimizer": 8 * weights,
        "kept": kept_bytes(tokens, layers, width, hidden),
    }


def most_tokens(
    memory: float,
    weights: float,
    layers: int,
    width: int,
    hidden: int,
    recompute: bool = False,
) -> int:
    """How many tokens a batch can have.

    recompute: keep only the input of each block, and compute the rest again.
    """
    if recompute:
        each = 2 * layers * width + kept_bytes(1, 1, width, hidden)
    else:
        each = kept_bytes(1, layers, width, hidden)
    return max(0, int((memory - 16 * weights) // each))
