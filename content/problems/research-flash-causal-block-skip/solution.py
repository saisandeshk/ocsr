def _spans(n: int, block: int) -> list[tuple[int, int]]:
    """The first and the last position of each block."""
    return [(start, min(start + block, n) - 1) for start in range(0, n, block)]


def tile_map(n: int, block_q: int, block_k: int) -> list[str]:
    """A string for each row of tiles: "#" needs no mask, "+" is hidden in part,
    "." can be left out."""
    return [
        "".join(
            "." if left > bottom else "#" if right <= top else "+"
            for left, right in _spans(n, block_k)
        )
        for top, bottom in _spans(n, block_q)
    ]


def wasted_scores(n: int, block_q: int, block_k: int) -> int:
    """How many scores are computed and then hidden."""
    computed = sum(
        (bottom - top + 1) * (right - left + 1)
        for top, bottom in _spans(n, block_q)
        for left, right in _spans(n, block_k)
        if left <= bottom
    )
    return computed - n * (n + 1) // 2
