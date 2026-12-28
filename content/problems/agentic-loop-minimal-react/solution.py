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
    trace = []
    for thought, action, action_input in steps[:max_steps]:
        if action == "finish":
            return trace + [(thought, action, action_input, "")]
        observation = observations.get((action, action_input), "NO_OBSERVATION_FOUND")
        trace.append((thought, action, action_input, observation))
    return trace


def call_tool(
    tools: dict[str, Callable[[str], object]], action: str, action_input: str
) -> str:
    """The result of a tool as text. An error is a result too."""
    if action not in tools:
        return f"ERROR: no tool {action}, there are: {', '.join(tools)}"
    try:
        return str(tools[action](action_input))
    except Exception as error:
        return f"ERROR: {type(error).__name__}: {error}"


def run_agent(
    model: Callable[[list[Step]], tuple[str, str, str]],
    tools: dict[str, Callable[[str], object]],
    max_steps: int,
) -> list[Step]:
    """Asks the model for the next step and carries it out,
    until it finishes or max_steps are used up."""
    trace = []
    while len(trace) < max_steps:
        thought, action, action_input = model(trace)
        if action == "finish":
            return trace + [(thought, action, action_input, "")]
        trace.append(
            (thought, action, action_input, call_tool(tools, action, action_input))
        )
    return trace
