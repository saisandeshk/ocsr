import numpy as np


def answer_mask(ids: list[int] | np.ndarray, start: list[int], end: int) -> np.ndarray:
    """True for every token of an answer, its end mark included.

    An answer begins behind the ids of `start`.
    """
    ...


def labels(
    ids: list[int] | np.ndarray, start: list[int], end: int, ignore: int = -100
) -> np.ndarray:
    """The tokens of the answers, and `ignore` everywhere else."""
    ...
