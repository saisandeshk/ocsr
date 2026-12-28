import math


def cosine(a: list[float], b: list[float]) -> float:
    """The cosine of the angle between a and b, or 0 if one of them has no direction."""
    ...


def memory_scores(
    memories: list[dict],
    query: list[float],
    now: float,
    decay: float,
    weights: tuple[float, float, float],
) -> list[float]:
    """Freshness, importance and similarity of each memory, weighted and added up."""
    ...


def top_memories(
    memories: list[dict],
    query: list[float],
    now: float,
    k: int,
    decay: float,
    weights: tuple[float, float, float],
) -> list[int]:
    """The indices of the k best memories, the best one first."""
    ...


def recall(
    memories: list[dict],
    query: list[float],
    now: float,
    k: int,
    decay: float,
    weights: tuple[float, float, float],
) -> list[int]:
    """Like top_memories, and the chosen memories count as used now."""
    ...
