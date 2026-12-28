import numpy as np


def block_table_lookup(
    block_table: list[int], token_idx: int, block_size: int
) -> tuple[int, int]:
    """The number of the block in which a token lies, and its place there."""
    entry, place = divmod(token_idx, block_size)
    return block_table[entry], place


def read_sequence(pool: np.ndarray, block_table: list[int], length: int) -> np.ndarray:
    """The entries of the first length tokens of a conversation in order, (length, d).

    pool: (blocks, b, d). block_table: the block for each b tokens of the text.
    """
    entries, places = np.divmod(np.arange(length), pool.shape[1])
    return pool[np.asarray(block_table, dtype=int)[entries], places]
