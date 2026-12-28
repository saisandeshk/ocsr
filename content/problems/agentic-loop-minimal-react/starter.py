from collections.abc import Callable

Step = tuple[str, str, str, str]


def run_react_loop(
    steps: list[tuple[str, str, str]],
    observations: dict[tuple[str, str], str],
    max_steps: int,
) -> list[Step]:
    """Replays a recorded run.

    Returns steps (thought, action, action_input, observation).
    """
    ...


def call_tool(
    tools: dict[str, Callable[[str], object]], action: str, action_input: str
) -> str:
    """The result of a tool as text. An error is a result too."""
    ...


def run_agent(
    model: Callable[[list[Step]], tuple[str, str, str]],
    tools: dict[str, Callable[[str], object]],
    max_steps: int,
) -> list[Step]:
    """Asks the model for the next step and carries it out,
    until it finishes or max_steps are used up."""
    ...
