import numpy as np


def ring_all_reduce(buffers: np.ndarray) -> list[np.ndarray]:
    """What the ranks hold after each step of a ring all-reduce,
    2 * (P - 1) arrays of the shape (P, n).

    buffers: (P, n), the row of each rank. n can be divided by P.
    """
    P, n = buffers.shape
    held = buffers.reshape(P, P, n // P)  # rank, piece, number
    states = []
    for phase in ("add", "pass on"):
        for t in range(P - 1):
            before, held = held, held.copy()
            for r in range(P):
                left = (r - 1) % P
                piece = (left - t) % P if phase == "add" else (left + 1 - t) % P
                if phase == "add":
                    held[r, piece] += before[left, piece]
                else:
                    held[r, piece] = before[left, piece]
            states.append(held.reshape(P, n))
    return states
