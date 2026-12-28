def num_blocks(n: int, block: int) -> int:
    """How many blocks n rows make. A smaller last block counts as one."""
    return (n + block - 1) // block


def units_by_head(batch: int, heads: int, n: int, block: int, cores: int) -> int:
    """The units of time if each head of each sequence is one job.

    A core does one block of queries in a unit.
    """
    rounds = num_blocks(batch * heads, cores)  # jobs fill rounds as rows fill blocks
    return rounds * num_blocks(n, block)


def units_by_block(batch: int, heads: int, n: int, block: int, cores: int) -> int:
    """The units of time if each block of queries of each head is one job."""
    return num_blocks(batch * heads * num_blocks(n, block), cores)
