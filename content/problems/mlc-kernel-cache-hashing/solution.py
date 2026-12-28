from collections.abc import Callable

import numpy as np


def canonical(program: list[tuple]) -> tuple[tuple[tuple, ...], list[str]]:
    """The lines with a number for each name, in the order in which the names turn up,
    and the inputs in that order."""
    numbers: dict[str, int] = {}
    lines = []
    for name, op, *args in program:
        read = [numbers.setdefault(x, len(numbers)) for x in args]
        lines.append((numbers.setdefault(name, len(numbers)), op, *read))
    made = {name for name, *_ in program}
    return tuple(lines), [x for x in numbers if x not in made]


class Kernels:
    """Compiled kernels, each made once for all programs that compute the same."""

    def __init__(self, compile: Callable):
        """compile(lines, shapes) returns a function of the input arrays."""
        self.compile = compile
        self.kept: dict[tuple, Callable] = {}

    def run(self, program: list[tuple], inputs: dict[str, np.ndarray]) -> np.ndarray:
        """The result of the last line."""
        lines, order = canonical(program)
        arrays = [inputs[x] for x in order]
        shapes = tuple((a.shape, a.dtype) for a in arrays)
        if (lines, shapes) not in self.kept:
            self.kept[lines, shapes] = self.compile(lines, shapes)
        return self.kept[lines, shapes](*arrays)


# Ready to use:

OPS = {"add": np.add, "sub": np.subtract, "mul": np.multiply, "matmul": np.matmul}


def compile_kernel(lines: tuple[tuple, ...], shapes: tuple) -> Callable:
    """A function that runs these lines on arrays,
    which it takes in the order of their numbers."""
    print("compiling for", [shape for shape, _ in shapes])
    made = {number for number, *_ in lines}
    inputs = sorted({x for _, _, *args in lines for x in args} - made)

    def kernel(*arrays: np.ndarray) -> np.ndarray:
        values = dict(zip(inputs, arrays, strict=True))
        for number, op, *args in lines:
            values[number] = OPS[op](*(values[x] for x in args))
        return values[lines[-1][0]]

    return kernel
