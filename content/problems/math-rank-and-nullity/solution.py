import numpy as np


def new_columns(A: np.ndarray) -> list[int]:
    """The indexes of the columns that are no mixture of the columns before them.

    A: (M, N).
    """
    rows, new = A.astype(float), []
    for j in range(rows.shape[1]):
        k = len(new)  # the first row that has no pivot yet
        if k == len(rows):
            break
        best = k + np.abs(rows[k:, j]).argmax()
        if abs(rows[best, j]) <= 1e-9:
            continue
        rows[[k, best]] = rows[[best, k]]
        rows[k + 1 :] -= np.outer(rows[k + 1 :, j] / rows[k, j], rows[k])
        new.append(j)
    return new
