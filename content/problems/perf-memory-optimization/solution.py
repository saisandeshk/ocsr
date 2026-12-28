def plan(tensors: list[tuple[str, int, int, int]]) -> tuple[dict[str, int], int]:
    """A first byte for each tensor (name, size, first line, last line),
    and how large the block has to be."""
    place: dict[str, int] = {}
    put: list[tuple[int, int, int, int]] = []  # first byte, end, first line, last line
    for name, size, first, last in sorted(tensors, key=lambda t: (-t[1], t[2], t[0])):
        at = 0
        for start, end, begins, ends in sorted(put):
            if begins <= last and first <= ends:
                if at + size <= start:
                    break
                at = max(at, end)
        place[name] = at
        put.append((at, at + size, first, last))
    return place, max((end for _, end, _, _ in put), default=0)


def most_alive(tensors: list[tuple[str, int, int, int]]) -> int:
    """The most bytes that are needed at one time. No plan can do with less."""
    return max(
        (
            sum(size for _, size, a, b in tensors if a <= t <= b)
            for _, _, t, _ in tensors
        ),
        default=0,
    )
