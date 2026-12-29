import inspect
from collections.abc import Callable
from typing import get_type_hints


class Injector:
    """Makes objects and all that they need, guided by the types of the parameters."""

    def __init__(self):
        self.makers: dict[type, Callable] = {}
        self.made: dict[type, object] = {}

    def bind(self, wanted: type, maker: Callable | None = None) -> None:
        """Says how an object of this type is made."""
        self.makers[wanted] = maker or wanted

    def get(self, wanted: type) -> object:
        """The one object of this type."""
        self._check(wanted, [], set())
        return self._make(wanted)

    def check(self) -> None:
        """Raises Unsolvable if one of the bound types cannot be made."""
        good = set()
        for wanted in self.makers:
            self._check(wanted, [], good)

    def _needs(self, wanted):
        """The names and types of the parameters that have to be handed in."""
        maker = self.makers[wanted]
        types = get_type_hints(maker.__init__ if isinstance(maker, type) else maker)
        return {
            name: types.get(name)
            for name, parameter in inspect.signature(maker).parameters.items()
            if parameter.default is parameter.empty or types.get(name) in self.makers
        }

    def _check(self, wanted, path, good):
        path = [*path, wanted]
        if wanted in path[:-1]:
            raise Unsolvable("circle", path)
        if wanted not in self.makers:
            raise Unsolvable("missing", path)
        if wanted not in good:
            for needed in self._needs(wanted).values():
                self._check(needed, path, good)
            good.add(wanted)

    def _make(self, wanted):
        if wanted not in self.made:
            needs = self._needs(wanted).items()
            parts = {name: self._make(needed) for name, needed in needs}
            self.made[wanted] = self.makers[wanted](**parts)
        return self.made[wanted]


# Ready to use:


class Unsolvable(Exception):
    """Something cannot be made, and the path that leads to it."""

    def __init__(self, reason: str, path: list[type]):
        super().__init__(f"{reason}: {' -> '.join(t.__name__ for t in path)}")
        self.reason, self.path = reason, path
