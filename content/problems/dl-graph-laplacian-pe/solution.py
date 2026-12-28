import numpy as np


def laplacian_pe(A: np.ndarray, k: int) -> np.ndarray:
    """k numbers for each node, (N, k): the eigenvectors of the Laplacian after
    the first one."""
    d = A.sum(axis=1)
    L = np.eye(len(A)) - A / np.sqrt(np.outer(d, d))
    found = np.linalg.eigh(L).eigenvectors[:, 1 : k + 1]
    return np.pad(found, ((0, 0), (0, k - found.shape[1])))


def two_sides(A: np.ndarray) -> np.ndarray:
    """True for each node on the same side of the cut as node 0, (N,)."""
    u = laplacian_pe(A, 1)[:, 0]
    return u * u[0] > 0


def random_signs(pe: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """The same positions, (N, k), with the sign of each column left
    or flipped by chance."""
    return pe * rng.choice([-1, 1], size=pe.shape[1])


# Ready to use:


def karate_club() -> tuple[np.ndarray, np.ndarray]:
    """The graph of the karate club, (34, 34),
    and the side of each member after the split, (34,)."""
    text = """0 1 2 3 4 5 6 7 8 10 11 12 13 17 19 21 31;1 2 3 7 13 17 19 21 30;
    2 3 7 8 9 13 27 28 32;3 7 12 13;4 6 10;5 6 10 16;6 16;8 30 32 33;9 33;13 33;
    14 32 33;15 32 33;18 32 33;19 33;20 32 33;22 32 33;23 25 27 29 32 33;24 25 27 31;
    25 31;26 29 33;27 33;28 31 33;29 32 33;30 32 33;31 32 33;32 33"""
    A = np.zeros((34, 34))
    for line in text.split(";"):
        node, *others = map(int, line.split())
        A[node, others] = A[others, node] = 1
    club = np.ones(34, dtype=int)
    club[[0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 11, 12, 13, 16, 17, 19, 21]] = 0
    return A, club
