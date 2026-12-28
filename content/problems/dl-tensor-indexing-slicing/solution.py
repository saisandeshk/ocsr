import numpy as np


def basic_slice(a: np.ndarray, start: int, stop: int) -> np.ndarray:
    """The rows start, ..., stop - 1 of a, as a window onto its memory.

    (n, ...) becomes (stop - start, ...).
    """
    return a[start:stop]


def boolean_mask(a: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """A copy of the rows of a for which mask, of shape (n,), is True."""
    return a[mask]


def fancy_index(a: np.ndarray, indices: np.ndarray) -> np.ndarray:
    """A copy of the rows of a with these numbers, in this order.

    (n, ...) becomes (len(indices), ...).
    """
    return a[indices]


def is_a_view_of(child: np.ndarray, parent: np.ndarray) -> bool:
    """Whether the two arrays share memory, so that a change in one can
    show in the other."""
    # child.base would name the owner of the memory,
    # which is not parent when parent is a window itself.
    return np.shares_memory(child, parent)
