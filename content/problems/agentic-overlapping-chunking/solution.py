def chunk_tokens(tokens: list, size: int, overlap: int) -> list[list]:
    """Chunks of size tokens. Neighbors share overlap tokens."""
    if overlap >= size:
        raise ValueError(
            f"an overlap of {overlap} does not move forward with chunks of {size}"
        )
    if not tokens:
        return []
    starts = range(0, max(len(tokens) - overlap, 1), size - overlap)
    return [tokens[start : start + size] for start in starts]


def join_hits(tokens: list, hits: list[int], size: int, overlap: int) -> list[list]:
    """The passages covered by the chunks with these numbers,
    in the order of the text."""
    spans = []
    for hit in sorted(hits):
        start = hit * (size - overlap)
        if spans and start <= spans[-1][1]:
            spans[-1][1] = start + size
        else:
            spans.append([start, start + size])
    return [tokens[start:end] for start, end in spans]
