import numpy as np

from _load import load_solution

normalize = load_solution("dl-graph-gcn").normalize


def propagate(X: np.ndarray, A: np.ndarray, steps: int, alpha: float) -> np.ndarray:
    """The features after 0, 1, ..., steps rounds of averaging, (steps + 1, N, D).

    X is (N, D), A (N, N).
    """
    A_hat, H = normalize(A), [X]
    for _ in range(steps):
        H.append((1 - alpha) * A_hat @ H[-1] + alpha * X)
    return np.stack(H)


def roughness(H: np.ndarray, A: np.ndarray) -> float:
    """How much the features H, (N, D), change along the edges of A, (N, N)."""
    V = H / np.sqrt(1 + A.sum(axis=1, keepdims=True))
    return float((A * ((V[:, None] - V) ** 2).sum(axis=2)).sum() / 2)


# Ready to use:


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
