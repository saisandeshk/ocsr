import numpy as np


def _unit(x: np.ndarray) -> np.ndarray:
    """Vectors of length 1 along the last axis. Zeros stay zeros."""
    length = np.linalg.norm(x, axis=-1, keepdims=True)
    return x / np.where(length > 0, length, 1)


def mmr_select(
    query: list[float], docs: list[list[float]], k: int, lam: float
) -> list[int]:
    """The indices of k documents that fit the query (d,) and differ from each other.

    docs (n, d).
    """
    query = _unit(np.asarray(query, dtype=float))
    docs = _unit(np.asarray(docs, dtype=float).reshape(len(docs), len(query)))
    relevance = docs @ query
    closest = np.zeros(len(docs))
    chosen = []
    for _ in range(min(k, len(docs))):
        score = lam * relevance - (1 - lam) * closest
        score[chosen] = -np.inf
        best = int(score.argmax())
        similarity = docs @ docs[best]
        closest = np.maximum(closest, similarity) if chosen else similarity
        chosen.append(best)
    return chosen
