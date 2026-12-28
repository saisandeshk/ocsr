import numpy as np

from _load import load_solution

auc_rank = load_solution("eval-auc-rank-statistic").auc_rank


def hide_edges(
    A: np.ndarray, count: int, rng: np.random.Generator
) -> tuple[np.ndarray, np.ndarray]:
    """The graph without `count` of its edges, (N, N),
    and the pairs that were hidden, (count, 2)."""
    hidden = rng.choice(np.argwhere(np.triu(A)), size=count, replace=False)
    rest = A.copy()
    rest[hidden[:, 0], hidden[:, 1]] = rest[hidden[:, 1], hidden[:, 0]] = 0
    return rest, hidden


def adamic_adar(A: np.ndarray) -> np.ndarray:
    """A score for each pair of nodes, (N, N): its common neighbors,
    those with few neighbors counting more."""
    degree = A.sum(axis=1)
    weight = np.where(degree > 1, 1 / np.log(np.maximum(degree, 2)), 0)
    scores = A * weight @ A
    np.fill_diagonal(scores, 0)
    return scores


def check(scores: np.ndarray, A: np.ndarray, hidden: np.ndarray) -> float:
    """The AUC of the hidden pairs, (count, 2),
    against all pairs without an edge in the full graph A, (N, N)."""
    i, j = np.triu_indices(len(A), 1)
    empty = A[i, j] == 0
    good, bad = scores[hidden[:, 0], hidden[:, 1]], scores[i[empty], j[empty]]
    return auc_rank(
        np.concatenate([good, bad]), np.repeat([1, 0], [len(good), len(bad)])
    )


# Ready to use:


def low_rank(A: np.ndarray, k: int) -> np.ndarray:
    """The matrix rebuilt from its k strongest eigenvectors, (N, N).

    Large values stand for likely edges.
    """
    values, vectors = np.linalg.eigh(A)
    strong = np.argsort(-np.abs(values))[:k]
    return vectors[:, strong] * values[strong] @ vectors[:, strong].T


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
