def kept_bytes(tokens: int, layers: int, width: int, hidden: int) -> int:
    """The bytes of all intermediate results that the way back needs,
    for a batch with so many tokens."""
    ...


def training_memory(
    weights: float, tokens: int, layers: int, width: int, hidden: int
) -> dict[str, float]:
    """The bytes for "weights", "gradients", "optimizer" and "kept"."""
    ...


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
    ...
