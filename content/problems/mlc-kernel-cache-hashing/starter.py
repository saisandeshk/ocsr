from collections.abc import Callable

import numpy as np


def canonical(program: list[tuple]) -> tuple[tuple[tuple, ...], list[str]]:
    """The lines with a number for each name, in the order in which the names turn up,
    and the inputs in that order."""
    ...


class Kernels:
    """Compiled kernels, each made once for all programs that compute the same."""

    def __init__(self, compile: Callable):
        """compile(lines, shapes) returns a function of the input arrays."""
        ...

    def run(self, program: list[tuple], inputs: dict[str, np.ndarray]) -> np.ndarray:
        """The result of the last line."""
        ...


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
