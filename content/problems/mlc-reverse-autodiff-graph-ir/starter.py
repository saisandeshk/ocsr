import numpy as np


def backward(
    program: list[tuple], loss: str, wanted: list[str]
) -> tuple[list[tuple], dict[str, str | None]]:
    """The lines that compute the gradient of the loss for each wanted name,
    and in which line each one stands.

    They are to run after the program.
    A name on which the loss does not depend has None.
    """
    ...


# Ready to use:

OPS = {
    "add": np.add,
    "sub": np.subtract,
    "mul": np.multiply,
    "neg": np.negative,
    "exp": np.exp,
    "relu": lambda a: np.maximum(a, 0.0),
    "step": lambda a: np.where(a > 0, 1.0, 0.0),
    "ones": np.ones_like,
}


def run(program: list[tuple], inputs: dict) -> dict:
    """All values by name, the inputs too."""
    values = dict(inputs)
    for name, op, *args in program:
        values[name] = OPS[op](*(values[x] for x in args))
    return values
