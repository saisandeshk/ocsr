import heapq


def paged_attention_allocate(block_size: int, total_blocks: int, events: list[tuple]) -> dict:
    """Handles ("append", name), ("fork", (name, new_name)) and ("free", name). Returns tables, free blocks, failure."""
    ...
