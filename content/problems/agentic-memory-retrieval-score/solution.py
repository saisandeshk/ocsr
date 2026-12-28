import math


def cosine(a: list[float], b: list[float]) -> float:
    """The cosine of the angle between a and b, or 0 if one of them has no direction."""
    lengths = math.hypot(*a) * math.hypot(*b)
    return sum(x * y for x, y in zip(a, b)) / lengths if lengths else 0.0


def memory_scores(
    memories: list[dict],
    query: list[float],
    now: float,
    decay: float,
    weights: tuple[float, float, float],
) -> list[float]:
    """Freshness, importance and similarity of each memory, weighted and added up."""
    w_recency, w_importance, w_similarity = weights
    return [
        w_recency * decay ** (now - memory["last_access"])
        + w_importance * memory["importance"] / 10
        + w_similarity * cosine(query, memory["embedding"])
        for memory in memories
    ]


def top_memories(
    memories: list[dict],
    query: list[float],
    now: float,
    k: int,
    decay: float,
    weights: tuple[float, float, float],
) -> list[int]:
    """The indices of the k best memories, the best one first."""
    scores = memory_scores(memories, query, now, decay, weights)
    return sorted(range(len(memories)), key=lambda i: -scores[i])[:k]


def recall(
    memories: list[dict],
    query: list[float],
    now: float,
    k: int,
    decay: float,
    weights: tuple[float, float, float],
) -> list[int]:
    """Like top_memories, and the chosen memories count as used now."""
    chosen = top_memories(memories, query, now, k, decay, weights)
    for i in chosen:
        memories[i]["last_access"] = now
    return chosen
