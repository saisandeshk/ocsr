class Experience:
    """What an agent has done so far, and how it went."""

    def __init__(self):
        """Nothing done yet."""
        ...

    def add(self, task: str, steps: list[str], success: bool) -> None:
        """Stores one run."""
        ...

    def best_plan(self, task: str) -> list[str] | None:
        """The steps with the best score for this task,
        or None if nothing similar was ever done."""
        ...
