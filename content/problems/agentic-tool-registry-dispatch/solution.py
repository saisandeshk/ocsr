import inspect
from collections.abc import Callable


class Toolbox:
    """Functions that a model can ask for by name."""

    def __init__(self):
        self.tools: dict[str, Callable] = {}

    def add(self, fn: Callable) -> Callable:
        """Takes a function under its own name, and returns it.

        ValueError if the name is taken.
        """
        if fn.__name__ in self.tools:
            raise ValueError(f"there is a tool {fn.__name__!r} already")
        self.tools[fn.__name__] = fn
        return fn

    def describe(self) -> list[str]:
        """For each tool its name, its signature and the first line of its docstring,
        sorted by name."""
        lines = []
        for name, fn in sorted(self.tools.items()):
            signature = inspect.signature(fn).replace(
                return_annotation=inspect.Signature.empty
            )
            lines.append(
                f"{name}{signature}: {fn.__doc__.strip().splitlines()[0].strip()}"
            )
        return lines

    def call(self, name: str, arguments: dict) -> dict:
        """{"ok": True, "result": ...} or {"ok": False, "error": ...}. Never raises."""
        if name not in self.tools:
            return {
                "ok": False,
                "error": f"no tool {name!r}, only {', '.join(sorted(self.tools))}",
            }
        fn = self.tools[name]
        try:
            inspect.signature(fn).bind(**arguments)
        except TypeError as e:
            return {"ok": False, "error": f"wrong arguments: {e}"}
        try:
            return {"ok": True, "result": fn(**arguments)}
        except Exception as e:
            return {"ok": False, "error": f"{type(e).__name__}: {e}"}
