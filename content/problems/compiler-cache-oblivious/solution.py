from collections.abc import Iterable, Iterator

from _load import load_solution

misses = load_solution("mlc-loop-tiling-interchange").misses


def halves(rows: int, cols: int) -> Iterator[tuple[int, int]]:
    """All places (i, j) of a table, in the order that comes from cutting the longer
    side in two again and again."""

    def walk(top: int, left: int, rows: int, cols: int) -> Iterator[tuple[int, int]]:
        if rows == cols == 1:
            yield top, left
        elif rows >= cols:
            half = rows // 2
            yield from walk(top, left, half, cols)
            yield from walk(top + half, left, rows - half, cols)
        else:
            half = cols // 2
            yield from walk(top, left, rows, half)
            yield from walk(top, left + half, rows, cols - half)

    if rows and cols:
        yield from walk(0, 0, rows, cols)


# Ready to use:


def by_rows(rows: int, cols: int) -> Iterator[tuple[int, int]]:
    """The two loops that everybody writes."""
    return ((i, j) for i in range(rows) for j in range(cols))


def by_tiles(rows: int, cols: int, tile: int) -> Iterator[tuple[int, int]]:
    """Four loops: from tile to tile, and through each tile."""
    for top in range(0, rows, tile):
        for left in range(0, cols, tile):
            for i in range(top, min(top + tile, rows)):
                for j in range(left, min(left + tile, cols)):
                    yield i, j


def transpose_trace(
    places: Iterable[tuple[int, int]], rows: int, cols: int
) -> Iterator[int]:
    """The addresses for B[j, i] = A[i, j], place by place.

    B lies behind A, and both row by row.
    """
    for i, j in places:
        yield i * cols + j
        yield rows * cols + j * rows + i
