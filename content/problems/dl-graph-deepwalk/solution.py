import numpy as np


def random_walks(
    A: np.ndarray, per_node: int, length: int, rng: np.random.Generator
) -> np.ndarray:
    """Walks along the edges of A, (N, N): (N * per_node, length) numbers of nodes."""
    neighbors = [np.flatnonzero(row) for row in A]
    walks = np.zeros((len(A) * per_node, length), dtype=int)
    walks[:, 0] = np.tile(np.arange(len(A)), per_node)
    for walk in walks:
        for t in range(1, length):
            walk[t] = rng.choice(neighbors[walk[t - 1]])
    return walks


def cooccurrence(walks: np.ndarray, window: int, N: int) -> np.ndarray:
    """How often each node stands at most `window` places away
    from each other one, (N, N)."""
    C = np.zeros((N, N))
    for d in range(1, window + 1):
        np.add.at(C, (walks[:, d:], walks[:, :-d]), 1)
    return C + C.T


# Ready to use:


def embed(C: np.ndarray, D: int) -> np.ndarray:
    """D numbers for each node, (N, D), with length 1,
    so that nodes with the same surroundings are close."""
    chance = np.outer(C.sum(axis=1), C.sum(axis=0)) / C.sum()
    more = np.log(np.maximum(C / chance, 1))
    U, S, _ = np.linalg.svd(more)
    E = U[:, :D] * np.sqrt(S[:D])
    return E / np.linalg.norm(E, axis=1, keepdims=True)


def karate_club() -> np.ndarray:
    """The graph of the karate club, (34, 34)."""
    text = """0 1 2 3 4 5 6 7 8 10 11 12 13 17 19 21 31;1 2 3 7 13 17 19 21 30;
    2 3 7 8 9 13 27 28 32;3 7 12 13;4 6 10;5 6 10 16;6 16;8 30 32 33;9 33;13 33;
    14 32 33;15 32 33;18 32 33;19 33;20 32 33;22 32 33;23 25 27 29 32 33;24 25 27 31;
    25 31;26 29 33;27 33;28 31 33;29 32 33;30 32 33;31 32 33;32 33"""
    A = np.zeros((34, 34))
    for line in text.split(";"):
        node, *others = map(int, line.split())
        A[node, others] = A[others, node] = 1
    return A
