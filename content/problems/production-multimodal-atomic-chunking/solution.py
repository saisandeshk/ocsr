def chunk_with_atomic_blocks(
    blocks: list[tuple[str, int]], max_chunk_size: int
) -> list[list[str]]:
    """The contents of the blocks, packed in order into chunks of at most
    max_chunk_size.

    blocks holds pairs (content, size). A larger block is a chunk of its own.
    """
    chunks, room = [], 0
    for content, size in blocks:
        if not chunks or size > room:
            chunks.append([])
            room = max_chunk_size
        chunks[-1].append(content)
        room -= size
    return chunks
