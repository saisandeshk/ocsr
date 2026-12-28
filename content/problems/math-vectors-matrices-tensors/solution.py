def place(index: tuple[int, ...], shape: tuple[int, ...]) -> int:
    """Where in one long row the entry of a tensor with this shape lies.

    The last axis runs fastest.
    """
    at = 0
    for i, length in zip(index, shape):
        at = at * length + i
    return at


def index_at(at: int, shape: tuple[int, ...]) -> tuple[int, ...]:
    """The index of the entry at this place of the long row. The reverse of place."""
    index = []
    for length in reversed(shape):
        at, i = divmod(at, length)
        index.append(i)
    return tuple(reversed(index))
