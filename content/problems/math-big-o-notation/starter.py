from collections.abc import Callable

Steps = Callable[[int], float]


def holds_from(f: Steps, g: Steps, C: float, limit: int) -> int | None:
    """The smallest n0 with f(n) <= C * g(n) for every n from n0 to limit.

    None if it fails at limit.
    """
    ...


def smallest_factor(f: Steps, g: Steps, n0: int, limit: int) -> float:
    """The smallest C with f(n) <= C * g(n) for every n from n0 to limit."""
    ...
