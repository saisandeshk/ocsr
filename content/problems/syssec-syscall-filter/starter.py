def run(program: list[tuple], call: dict[str, int]) -> tuple[str, int]:
    """The verdict of a filter on a call, and how many instructions it took."""
    ...


def verify(program: list[tuple]) -> bool:
    """Whether the filter has only known instructions, stays inside itself
    and always ends with a verdict."""
    ...


def build(verdicts: dict[int, str], default: str, arch: int) -> list[tuple]:
    """A filter that finds the verdict on a call number in few steps.
    Calls of another arch get "kill"."""
    ...
