def vllm_num_blocks(seq_len: int, block_size: int) -> int:
    """How many blocks seq_len tokens need.

    A partly used block counts as a whole one.
    """
    return (seq_len + block_size - 1) // block_size


def fit_reserved(lengths: list[int], pool: int, longest: int) -> int:
    """How many conversations fit into pool tokens if room for the longest possible
    one is kept for each."""
    return min(len(lengths), pool // longest)


def fit_paged(lengths: list[int], pool: int, block_size: int) -> int:
    """How many conversations fit, in order, if each takes only the blocks
    that it needs."""
    free = pool // block_size
    for count, length in enumerate(lengths):
        free -= vllm_num_blocks(length, block_size)
        if free < 0:
            return count
    return len(lengths)
