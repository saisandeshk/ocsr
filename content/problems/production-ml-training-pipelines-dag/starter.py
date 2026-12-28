import hashlib
import json
from collections.abc import Callable

Step = tuple[str, list[str], Callable]


class Pipeline:
    """Steps that take the results of others, and run only if something has
    changed for them."""

    def __init__(self, steps: dict[str, Step]):
        """steps:
        name -> (code, the names of the steps it needs, a function of their results)."""
        ...

    def key(self, name: str) -> str:
        """What the result of a step depends on, as a hash: its name,
        its code and the keys of the steps it needs."""
        ...

    def result(self, name: str, store: dict[str, object]) -> object:
        """The result of a step, taken from the store if it is there,
        and put into it otherwise."""
        ...
