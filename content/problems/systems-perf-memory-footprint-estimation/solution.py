def fixed_bytes(params: int, optimizer: str) -> int:
    """The bytes for the weights, their gradients and the numbers of the optimizer:
    "sgd", "momentum" or "adam"."""
    extra = {"sgd": 0, "momentum": 1, "adam": 2}
    if optimizer not in extra:
        raise ValueError(f"{optimizer!r} is none of {', '.join(extra)}")
    return 4 * params * (2 + extra[optimizer])


def largest_batch(
    memory: int, params: int, optimizer: str, kept: int, bytes_each: int = 4
) -> int:
    """How many examples fit into memory bytes,
    if the forward pass keeps so many numbers for each. 0 if none does."""
    return max(memory - fixed_bytes(params, optimizer), 0) // (kept * bytes_each)
