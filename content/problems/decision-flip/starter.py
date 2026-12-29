import math

Scores = dict[str, dict[str, float]]


def winner(scores: Scores, weights: dict[str, float]) -> str:
    """The option with the largest weighted sum."""
    ...


def safe_range(
    scores: Scores, weights: dict[str, float], criterion: str
) -> tuple[float, float]:
    """Between which limits this weight can be moved without a new winner."""
    ...


def closest_flip(scores: Scores, weights: dict[str, float]) -> tuple[str, float] | None:
    """The weight, and its limit, that is reached by the smallest relative change."""
    ...
