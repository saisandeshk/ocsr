import numpy as np


def matmul(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """The matrix product of a and b, written out.

    a: (..., m, n) and b: (..., n, p). The result is (..., m, p).
    A vector (n,) counts as a row on the left and as a column on the right,
    and leaves no axis in the result.
    """
    left = a[None, :] if a.ndim == 1 else a
    right = b[:, None] if b.ndim == 1 else b
    if left.shape[-1] != right.shape[-2]:
        raise ValueError(
            f"rows of {left.shape[-1]} numbers do not fit columns of {right.shape[-2]}"
        )

    # (..., m, 1, n) times (..., 1, p, n): each row beside each column.
    columns = np.swapaxes(right, -1, -2)
    product = (left[..., :, None, :] * columns[..., None, :, :]).sum(axis=-1)

    if a.ndim == 1:
        product = product[..., 0, :]
    if b.ndim == 1:
        product = product[..., 0]
    return product
