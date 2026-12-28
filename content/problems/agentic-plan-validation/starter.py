from collections.abc import Callable

Plan = list[dict]
Tools = dict[str, tuple[set[str], set[str]]]


def problems(plan: Plan, tools: Tools) -> list[str]:
    """Everything that is wrong with a plan and can be seen without running it."""
    ...


def execute(
    plan: Plan, tools: Tools, run: Callable[[str, dict], object]
) -> dict[str, object]:
    """The result of each step by its id.

    Nothing is run if anything is wrong with the plan.
    """
    ...
