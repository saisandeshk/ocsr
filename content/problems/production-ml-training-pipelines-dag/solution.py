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
        self.steps = steps

    def key(self, name: str) -> str:
        """What the result of a step depends on, as a hash: its name,
        its code and the keys of the steps it needs."""
        code, needs, _ = self.steps[name]
        return hashlib.sha256(
            json.dumps([name, code, [self.key(x) for x in needs]]).encode()
        ).hexdigest()

    def result(self, name: str, store: dict[str, object]) -> object:
        """The result of a step, taken from the store if it is there,
        and put into it otherwise."""
        key = self.key(name)
        if key not in store:
            _, needs, run = self.steps[name]
            store[key] = run(*(self.result(x, store) for x in needs))
        return store[key]
