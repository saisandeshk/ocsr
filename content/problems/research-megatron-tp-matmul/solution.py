import numpy as np

Grid = list[list[np.ndarray]]


def tiles(M: np.ndarray, q: int) -> Grid:
    """The matrix cut into q rows of q equal tiles."""
    return [np.split(row, q, axis=1) for row in np.split(M, q)]


def whole(grid: Grid) -> np.ndarray:
    """The matrix that consists of these tiles."""
    return np.concatenate([np.concatenate(row, axis=1) for row in grid])


def grid_product(A: Grid, B: Grid) -> Grid:
    """The tiles of the product, computed in rounds with what send_row
    and send_column bring."""
    q = len(A)
    C = [
        [np.zeros((A[i][0].shape[0], B[0][j].shape[1])) for j in range(q)]
        for i in range(q)
    ]
    for k in range(q):
        from_row, from_column = send_row(A, k), send_column(B, k)
        for i in range(q):
            for j in range(q):
                C[i][j] += from_row[i][j] @ from_column[i][j]
    return C


def received(m: int, n: int, p: int, q: int) -> int:
    """How many numbers a card receives from others for a product (m, n) @ (n, p)
    on q * q cards."""
    return (q - 1) * ((m // q) * (n // q) + (n // q) * (p // q))


def send_row(A: Grid, k: int) -> Grid:
    return [[row[k].copy() for _ in row] for row in A]


def send_column(B: Grid, k: int) -> Grid:
    return [[tile.copy() for tile in B[k]] for _ in B]
