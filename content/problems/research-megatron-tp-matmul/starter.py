import numpy as np

Grid = list[list[np.ndarray]]


def tiles(M: np.ndarray, q: int) -> Grid:
    """The matrix cut into q rows of q equal tiles."""
    ...


def whole(grid: Grid) -> np.ndarray:
    """The matrix that consists of these tiles."""
    ...


def grid_product(A: Grid, B: Grid) -> Grid:
    """The tiles of the product, computed in rounds with what send_row
    and send_column bring."""
    ...


def received(m: int, n: int, p: int, q: int) -> int:
    """How many numbers a card receives from others for a product (m, n) @ (n, p)
    on q * q cards."""
    ...


# Ready to use:


def send_row(A: Grid, k: int) -> Grid:
    return [[row[k].copy() for _ in row] for row in A]


def send_column(B: Grid, k: int) -> Grid:
    return [[tile.copy() for tile in B[k]] for _ in B]
