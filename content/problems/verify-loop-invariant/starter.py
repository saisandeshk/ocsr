from collections.abc import Callable, Iterable

State = dict[str, int]
Condition = Callable[[State], bool]


def failure(
    states: Iterable[State],
    start: Condition,
    guard: Condition,
    body: Callable[[State], State],
    goal: Condition,
    invariant: Condition,
) -> tuple[str, State] | None:
    """The first demand on a loop invariant that some state breaks, with that state:
    "start", "step" or "goal". None if the invariant fulfills all three."""
    ...


def power_invariant(s: State) -> bool:
    """What is true in every round of the fast power, with x, n, r, b and e."""
    ...
