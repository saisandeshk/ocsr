class Experience:
    """What an agent has done so far, and how it went."""

    def __init__(self):
        """Nothing done yet."""
        self.runs: list[tuple[set[str], tuple[str, ...], bool]] = []

    def add(self, task: str, steps: list[str], success: bool) -> None:
        """Stores one run."""
        self.runs.append((set(task.lower().split()), tuple(steps), success))

    def best_plan(self, task: str) -> list[str] | None:
        """The steps with the best score for this task,
        or None if nothing similar was ever done."""
        words = set(task.lower().split())
        sums: dict[tuple[str, ...], tuple[float, float]] = {}
        for other, steps, success in self.runs:
            if near := len(words & other) / max(1, len(words | other)):
                won, all_ = sums.get(steps, (0.0, 0.0))
                sums[steps] = won + near * success, all_ + near
        if not sums:
            return None
        return list(
            max(sums, key=lambda plan: (0.5 + sums[plan][0]) / (1 + sums[plan][1]))
        )
