import inspect
from collections.abc import Callable
from typing import get_type_hints


class Injector:
    """Makes objects and all that they need, guided by the types of the parameters."""

    def __init__(self):
        ...

    def bind(self, wanted: type, maker: Callable | None = None) -> None:
        """Says how an object of this type is made."""
        ...

    def get(self, wanted: type) -> object:
        """The one object of this type."""
        ...

    def check(self) -> None:
        """Raises Unsolvable if one of the bound types cannot be made."""
        ...


# Ready to use:


class Unsolvable(Exception):
    """Something cannot be made, and the path that leads to it."""

    def __init__(self, reason: str, path: list[type]):
        super().__init__(f"{reason}: {' -> '.join(t.__name__ for t in path)}")
        self.reason, self.path = reason, path
