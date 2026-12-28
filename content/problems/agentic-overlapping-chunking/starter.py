def chunk_tokens(tokens: list, size: int, overlap: int) -> list[list]:
    """Chunks of size tokens. Neighbors share overlap tokens."""
    ...


def join_hits(tokens: list, hits: list[int], size: int, overlap: int) -> list[list]:
    """The passages covered by the chunks with these numbers,
    in the order of the text."""
    ...
