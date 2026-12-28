import numpy as np


def clip_loss(scores: np.ndarray) -> float:
    """The mean loss of pictures that choose a caption,
    and of captions that choose a picture.

    scores: (N, N), a row for each picture, a column for each caption,
    the right pairs on the diagonal.
    """
    ...


def siglip_loss(scores: np.ndarray, bias: float) -> float:
    """The loss of a separate yes or no question for each of the pairs, divided by N."""
    ...


def siglip_in_pieces(
    images: np.ndarray, texts: np.ndarray, scale: float, bias: float, size: int
) -> float:
    """The same loss for vectors (N, D) of length 1,
    with at most size * size scores at a time."""
    ...
