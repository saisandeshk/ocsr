from collections.abc import Callable

Agent = Callable[[str, list[tuple[str, str]]], tuple]


def run(
    agents: dict[str, Agent], start: str, task: str, most: int
) -> tuple[str, str, list[str]]:
    """How the case ended ("answer", "circle" or "limit"), the text that goes with it,
    and who was asked."""
    ...
