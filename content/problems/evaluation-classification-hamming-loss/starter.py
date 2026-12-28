import numpy as np


def hamming_loss(Y: np.ndarray, P: np.ndarray) -> float:
    """The share of all entries that are wrong.

    Y, P: (N, L) of bool, truth and answers.
    """
    ...


def exact_match(Y: np.ndarray, P: np.ndarray) -> float:
    """The share of the rows in which every entry is right."""
    ...


def jaccard(Y: np.ndarray, P: np.ndarray) -> float:
    """What both sets of a row have in common, over what is in either of them.

    The mean over the rows.
    """
    ...
