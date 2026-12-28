import numpy as np


def clip_loss(scores: np.ndarray) -> float:
    """The mean loss of pictures that choose a caption,
    and of captions that choose a picture.

    scores: (N, N), a row for each picture, a column for each caption,
    the right pairs on the diagonal.
    """
    right = np.diag(scores)
    by_picture = np.logaddexp.reduce(scores, axis=1) - right
    by_caption = np.logaddexp.reduce(scores, axis=0) - right
    return float((by_picture.mean() + by_caption.mean()) / 2)


def siglip_loss(scores: np.ndarray, bias: float) -> float:
    """The loss of a separate yes or no question for each of the pairs, divided by N."""
    numbers = np.arange(len(scores))
    return piece(scores, bias, numbers, numbers) / len(scores)


def siglip_in_pieces(
    images: np.ndarray, texts: np.ndarray, scale: float, bias: float, size: int
) -> float:
    """The same loss for vectors (N, D) of length 1,
    with at most size * size scores at a time."""
    N, total = len(images), 0.0
    parts = [np.arange(start, min(start + size, N)) for start in range(0, N, size)]
    for rows in parts:
        for columns in parts:
            total += piece(scale * images[rows] @ texts[columns].T, bias, rows, columns)
    return total / N


def piece(
    scores: np.ndarray, bias: float, rows: np.ndarray, columns: np.ndarray
) -> float:
    """The loss of all pairs in a piece of the table with these rows and columns."""
    answer = np.where(rows[:, None] == columns, 1.0, -1.0)
    return float(np.logaddexp(0, -answer * (scores + bias)).sum())
