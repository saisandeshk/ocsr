import numpy as np


def normalize(A: np.ndarray) -> np.ndarray:
    """The matrix that a GCN multiplies with, (N, N). A: the graph, (N, N)."""
    A = A + np.eye(len(A))
    d = A.sum(axis=1)
    return A / np.sqrt(np.outer(d, d))


def gcn_layer(H: np.ndarray, A_hat: np.ndarray, W: np.ndarray) -> np.ndarray:
    """New features, (N, D_out), from features H, (N, D_in),
    and weights W, (D_in, D_out)."""
    return A_hat @ H @ W


def gcn_layer_back(
    grad: np.ndarray, H: np.ndarray, A_hat: np.ndarray, W: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """The gradients with respect to H, (N, D_in), and W, (D_in, D_out),
    from that of the output, (N, D_out)."""
    return A_hat.T @ (grad @ W.T), (A_hat @ H).T @ grad


# Ready to use:


def train(A: np.ndarray, known: dict[int, int], steps: int = 200) -> np.ndarray:
    """Scores of all nodes for two classes, (N, 2).

    Two layers learn from the labels of a few, {node: label}.
    """
    rng = np.random.default_rng(0)
    A_hat, X, nodes, labels = (
        normalize(A),
        np.eye(len(A)),
        list(known),
        list(known.values()),
    )
    W0, W1 = 0.3 * rng.normal(size=(len(A), 8)), 0.3 * rng.normal(size=(8, 2))
    for _ in range(steps):
        inside = gcn_layer(X, A_hat, W0)
        H = np.maximum(inside, 0)
        scores = gcn_layer(H, A_hat, W1)
        p = np.exp(scores[nodes]) / np.exp(scores[nodes]).sum(axis=1, keepdims=True)
        grad = np.zeros_like(scores)
        grad[nodes] = (p - np.eye(2)[labels]) / len(nodes)
        grad_H, grad_W1 = gcn_layer_back(grad, H, A_hat, W1)
        _, grad_W0 = gcn_layer_back(grad_H * (inside > 0), X, A_hat, W0)
        W0, W1 = W0 - grad_W0, W1 - grad_W1
    return scores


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
