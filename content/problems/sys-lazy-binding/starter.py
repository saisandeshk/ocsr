from collections.abc import Sequence
from typing import NamedTuple


class Module(NamedTuple):
    defines: set[str]
    uses: set[str]
    needs: list[str]


def search_order(
    modules: dict[str, Module], program: str, preload: Sequence[str] = ()
) -> list[str]:
    """returns: the program, the preloaded files and all needs, level by level"""
    ...


class Binder:
    """Finds the functions that the modules of one process call."""

    def __init__(
        self,
        modules: dict[str, Module],
        program: str,
        preload: Sequence[str] = (),
        now: bool = False,
    ) -> None:
        """now: whether to fill the slots for all uses of all modules here"""
        ...

    def call(self, module: str, name: str) -> str:
        """returns: the file whose function runs when module calls name"""
        ...

    def after(self, module: str, name: str) -> str:
        """returns: the first file behind module in the order that defines name"""
        ...
