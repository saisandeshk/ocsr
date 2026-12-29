Square = tuple[int, int]


def cover(n: int, hole: Square) -> list[list[Square]]:
    """Covers a board of 2**n by 2**n squares without the hole with L-shaped pieces.

    Returns the pieces, each a list of three squares (row, column).
    """
    pieces = []

    def fill(top, left, size, hole):
        if size == 1:
            return
        half = size // 2
        middle = []  # the squares at the center that the first piece covers
        for down in (0, 1):
            for right in (0, 1):
                quarter = (top + down * half, left + right * half)
                taken = (top + half - 1 + down, left + half - 1 + right)
                if all(q <= h < q + half for q, h in zip(quarter, hole)):
                    taken = hole
                else:
                    middle.append(taken)
                fill(*quarter, half, taken)
        pieces.append(middle)

    fill(0, 0, 2**n, hole)
    return pieces
