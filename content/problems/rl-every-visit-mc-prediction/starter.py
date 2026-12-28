from collections.abc import Hashable


def visit_values(
    episodes: list[list[tuple[Hashable, float]]], gamma: float, every: bool
) -> dict[Hashable, float]:
    """The mean return of each state, over every visit or over the first
    one of each episode. An episode is a list of (state, reward)."""
    ...
