def standard_bytes(n: int, d: int, itemsize: int) -> int:
    """The bytes that three kernels read and write: the scores, the softmax,
    the product with the values."""
    scores = 2 * n * d + n * n
    softmax = 2 * n * n
    output = n * n + 2 * n * d
    return (scores + softmax + output) * itemsize


def tiled_bytes(n: int, d: int, block: int, itemsize: int) -> int:
    """The bytes that FlashAttention reads and writes,
    with block rows of queries at a time."""
    blocks = (n + block - 1) // block
    queries_and_output = 2 * n * d
    keys_and_values = 2 * n * d * blocks  # each block walks over all of them
    return (queries_and_output + keys_and_values) * itemsize
