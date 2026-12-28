def vllm_num_blocks(seq_len: int, block_size: int) -> int:
    """How many blocks seq_len tokens need.

    A partly used block counts as a whole one.
    """
    ...


def fit_reserved(lengths: list[int], pool: int, longest: int) -> int:
    """How many conversations fit into pool tokens if room for the longest possible
    one is kept for each."""
    ...


def fit_paged(lengths: list[int], pool: int, block_size: int) -> int:
    """How many conversations fit, in order, if each takes only the blocks
    that it needs."""
    ...
