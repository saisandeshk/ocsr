import inspect
from collections.abc import Callable


class Toolbox:
    """Functions that a model can ask for by name."""

    def __init__(self):
        ...

    def add(self, fn: Callable) -> Callable:
        """Takes a function under its own name, and returns it.

        ValueError if the name is taken.
        """
        ...

    def describe(self) -> list[str]:
        """For each tool its name, its signature and the first line of its docstring,
        sorted by name."""
        ...

    def call(self, name: str, arguments: dict) -> dict:
        """{"ok": True, "result": ...} or {"ok": False, "error": ...}. Never raises."""
        ...
