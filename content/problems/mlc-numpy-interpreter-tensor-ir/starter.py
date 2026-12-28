import numpy as np


def last_uses(program: list[tuple], outputs: list[str]) -> list[list[str]]:
    """For each line the results that no later line reads, sorted.

    Outputs and inputs are not among them.
    """
    ...


def run(
    program: list[tuple], inputs: dict[str, np.ndarray], outputs: list[str]
) -> tuple[dict[str, np.ndarray], int]:
    """The outputs by name, and the most bytes that the results of the lines
    held at one time."""
    ...


# Ready to use:

OPS = {
    "add": np.add,
    "sub": np.subtract,
    "mul": np.multiply,
    "matmul": np.matmul,
    "relu": lambda a: np.maximum(a, 0),
}
