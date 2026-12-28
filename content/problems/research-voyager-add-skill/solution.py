from collections.abc import Callable


class Library:
    """Skills that call each other.

    A new one is taken in only if all of them work afterwards.
    """

    def __init__(self):
        self.skills: dict[str, tuple[Callable, Callable]] = {}

    def add(
        self, name: str, skill: Callable, check: Callable[["Library"], bool]
    ) -> list[str]:
        """Take a skill in, unless a check fails.

        The names of the skills whose checks failed.
        """
        before = dict(self.skills)
        self.skills[name] = (skill, check)
        failed = [
            n for n, (_, works) in list(self.skills.items()) if not self._passes(works)
        ]
        if failed:
            self.skills = before
        return failed

    def run(self, name: str, *args):
        """Run a skill of the library with these arguments."""
        return self.skills[name][0](self, *args)

    def names(self) -> list[str]:
        """The names of all skills, the oldest first."""
        return list(self.skills)

    def _passes(self, check: Callable) -> bool:
        try:
            return bool(check(self))
        except Exception:
            return False
