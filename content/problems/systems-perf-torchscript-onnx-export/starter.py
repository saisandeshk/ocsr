from __future__ import annotations

from collections.abc import Callable

Line = tuple[str, str, "str | float", "str | float"]


class Traced:
    """A number that writes down what is done with it."""

    def __init__(self, value: float, name: str, program: list[Line]):
        """The value, its name in the program, and the list
        into which every line goes."""
        ...

    def __add__(self, other: Traced | float) -> Traced:
        """self + other"""
        ...

    def __radd__(self, other: float) -> Traced:
        """other + self, for a plain number on the left"""
        ...

    def __mul__(self, other: Traced | float) -> Traced:
        """self * other"""
        ...

    def __rmul__(self, other: float) -> Traced:
        """other * self, for a plain number on the left"""
        ...

    def __gt__(self, other: Traced | float) -> bool:
        """self > other, a plain True or False. Nothing is written down."""
        ...


def trace(f: Callable, *example: float) -> tuple[list[Line], str | float]:
    """Runs f on the example, and returns the lines that were written down and where
    the result stands."""
    ...


def differs(f: Callable, example: tuple, others: list[tuple]) -> list[tuple]:
    """Those of the other inputs for which the recording of the example says
    something else than f."""
    ...


# Ready to use:

OPS = {"add": lambda a, b: a + b, "mul": lambda a, b: a * b}


def replay(program: list[Line], result: str | float, *inputs: float) -> float:
    """Runs the lines on other inputs, without the function that they came from."""
    values = {f"x{i}": x for i, x in enumerate(inputs)}
    for name, op, *args in program:
        values[name] = OPS[op](*(values.get(a, a) for a in args))
    return values.get(result, result)
