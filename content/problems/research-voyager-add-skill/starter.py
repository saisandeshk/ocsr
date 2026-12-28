from collections.abc import Callable


class Library:
    """Skills that call each other.

    A new one is taken in only if all of them work afterwards.
    """

    def __init__(self):
        ...

    def add(
        self, name: str, skill: Callable, check: Callable[["Library"], bool]
    ) -> list[str]:
        """Take a skill in, unless a check fails.

        The names of the skills whose checks failed.
        """
        ...

    def run(self, name: str, *args):
        """Run a skill of the library with these arguments."""
        ...

    def names(self) -> list[str]:
        """The names of all skills, the oldest first."""
        ...
