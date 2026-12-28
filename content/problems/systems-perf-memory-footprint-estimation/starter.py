def fixed_bytes(params: int, optimizer: str) -> int:
    """The bytes for the weights, their gradients and the numbers of the optimizer:
    "sgd", "momentum" or "adam"."""
    ...


def largest_batch(
    memory: int, params: int, optimizer: str, kept: int, bytes_each: int = 4
) -> int:
    """How many examples fit into memory bytes,
    if the forward pass keeps so many numbers for each. 0 if none does."""
    ...
