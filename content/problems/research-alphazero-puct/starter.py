from collections.abc import Callable

import numpy as np


def puct(W: np.ndarray, N: np.ndarray, P: np.ndarray, c: float) -> np.ndarray:
    """How worthwhile it is to look at each move, (A,): what it has brought,
    and how little is known about it."""
    ...


def search(
    root: tuple,
    net: Callable[[tuple], tuple[np.ndarray, float]],
    simulations: int,
    c: float,
) -> np.ndarray:
    """How often each move of the root, (A,), was looked at in so many simulations."""
    ...


def policy(N: np.ndarray, tau: float) -> np.ndarray:
    """Probabilities, (A,), that grow with the visits, (A,): sharper for a small tau."""
    ...


# Ready to use:
def moves(state: tuple) -> list[tuple[int, int]]:
    """All moves (heap, stones). The heaps are counted from 0."""
    return [
        (heap, stones)
        for heap, size in enumerate(state)
        for stones in range(1, size + 1)
    ]


def play(state: tuple, move: tuple[int, int]) -> tuple:
    """The position after a move, with the heaps in order of size."""
    heap, stones = move
    return tuple(sorted(size - stones * (i == heap) for i, size in enumerate(state)))
