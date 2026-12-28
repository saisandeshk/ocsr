def standard_bytes(n: int, d: int, itemsize: int) -> int:
    """The bytes that three kernels read and write: the scores, the softmax,
    the product with the values."""
    ...


def tiled_bytes(n: int, d: int, block: int, itemsize: int) -> int:
    """The bytes that FlashAttention reads and writes,
    with block rows of queries at a time."""
    ...
