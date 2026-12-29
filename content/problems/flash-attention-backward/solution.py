from collections.abc import Iterator

import numpy as np


def tiles(
    Q: np.ndarray, K: np.ndarray, block: int
) -> Iterator[tuple[slice, slice, np.ndarray]]:
    """yields: queries, keys and their scores, without the tiles in the future"""
    for i in range(0, len(Q), block):
        rows = slice(i, i + block)
        for j in range(0, i + 1, block):
            columns = slice(j, j + block)
            S = Q[rows] @ K[columns].T / np.sqrt(Q.shape[1])
            if i == j:
                S[~np.tri(len(S), dtype=bool)] = -np.inf
            yield rows, columns, S


def flash_forward(
    Q: np.ndarray, K: np.ndarray, V: np.ndarray, block: int
) -> tuple[np.ndarray, np.ndarray]:
    largest = np.full((len(Q), 1), -np.inf)
    total = np.zeros((len(Q), 1))
    O = np.zeros_like(V)
    for rows, columns, S in tiles(Q, K, block):
        new = np.maximum(largest[rows], S.max(axis=1, keepdims=True))
        shrink = np.exp(largest[rows] - new)
        E = np.exp(S - new)
        total[rows] = shrink * total[rows] + E.sum(axis=1, keepdims=True)
        O[rows] = shrink * O[rows] + E @ V[columns]
        largest[rows] = new
    return O / total, (largest + np.log(total))[:, 0]


def flash_backward(
    Q: np.ndarray,
    K: np.ndarray,
    V: np.ndarray,
    O: np.ndarray,
    L: np.ndarray,
    dO: np.ndarray,
    block: int,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    dQ, dK, dV = np.zeros_like(Q), np.zeros_like(K), np.zeros_like(V)
    D = (dO * O).sum(axis=1, keepdims=True)
    for rows, columns, S in tiles(Q, K, block):
        P = np.exp(S - L[rows, None])
        dV[columns] += P.T @ dO[rows]
        dS = P * (dO[rows] @ V[columns].T - D[rows]) / np.sqrt(Q.shape[1])
        dQ[rows] += dS @ K[columns]
        dK[columns] += dS.T @ Q[rows]
    return dQ, dK, dV
