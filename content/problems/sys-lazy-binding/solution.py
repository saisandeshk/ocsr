from collections.abc import Sequence
from typing import NamedTuple


class Module(NamedTuple):
    defines: set[str]
    uses: set[str]
    needs: list[str]


def search_order(
    modules: dict[str, Module], program: str, preload: Sequence[str] = ()
) -> list[str]:
    order = list(dict.fromkeys([program, *preload]))
    for file in order:
        order.extend(n for n in dict.fromkeys(modules[file].needs) if n not in order)
    return order


class Binder:
    def __init__(
        self,
        modules: dict[str, Module],
        program: str,
        preload: Sequence[str] = (),
        now: bool = False,
    ) -> None:
        self.modules = modules
        self.order = search_order(modules, program, preload)
        self.slots: dict[tuple[str, str], str] = {}
        self.searched = 0
        if now:
            for module in self.order:
                for name in modules[module].uses:
                    self.call(module, name)

    def _search(self, files: list[str], name: str) -> str:
        for file in files:
            self.searched += 1
            if name in self.modules[file].defines:
                return file
        raise LookupError(f"undefined symbol: {name}")

    def call(self, module: str, name: str) -> str:
        if (module, name) not in self.slots:
            self.slots[module, name] = self._search(self.order, name)
        return self.slots[module, name]

    def after(self, module: str, name: str) -> str:
        return self._search(self.order[self.order.index(module) + 1 :], name)
