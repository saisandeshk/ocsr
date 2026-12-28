from collections.abc import Callable

import numpy as np


def puct(W: np.ndarray, N: np.ndarray, P: np.ndarray, c: float) -> np.ndarray:
    """How worthwhile it is to look at each move, (A,): what it has brought,
    and how little is known about it."""
    return W / np.maximum(N, 1) + c * P * np.sqrt(1 + N.sum()) / (1 + N)


def search(
    root: tuple,
    net: Callable[[tuple], tuple[np.ndarray, float]],
    simulations: int,
    c: float,
) -> np.ndarray:
    """How often each move of the root, (A,), was looked at in so many simulations."""
    tree = {}

    def visit(state: tuple) -> float:
        """The value for the player whose turn it is."""
        if not moves(state):
            return -1.0
        if state not in tree:
            P, value = net(state)
            tree[state] = np.zeros(len(P)), np.zeros(len(P)), P
            return value
        W, N, P = tree[state]
        a = puct(W, N, P, c).argmax()
        value = -visit(play(state, moves(state)[a]))
        W[a] += value
        N[a] += 1
        return value

    for _ in range(simulations + 1):
        visit(root)
    return tree[root][1]


def policy(N: np.ndarray, tau: float) -> np.ndarray:
    """Probabilities, (A,), that grow with the visits, (A,): sharper for a small tau."""
    with np.errstate(divide="ignore"):
        z = np.log(N) / tau
    p = np.exp(z - z.max())
    return p / p.sum()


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
