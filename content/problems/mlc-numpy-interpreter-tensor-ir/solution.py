import numpy as np


def last_uses(program: list[tuple], outputs: list[str]) -> list[list[str]]:
    """For each line the results that no later line reads, sorted.

    Outputs and inputs are not among them.
    """
    made = {name for name, *_ in program}
    seen, going = set(outputs), []
    for name, _, *args in reversed(program):
        last = ({name, *args} & made) - seen
        seen |= last
        going.append(sorted(last))
    return going[::-1]


def run(
    program: list[tuple], inputs: dict[str, np.ndarray], outputs: list[str]
) -> tuple[dict[str, np.ndarray], int]:
    """The outputs by name, and the most bytes that the results of the lines
    held at one time."""
    values = dict(inputs)
    held = peak = 0
    for (name, op, *args), going in zip(program, last_uses(program, outputs)):
        values[name] = OPS[op](*(values[x] for x in args))
        held += values[name].nbytes
        peak = max(peak, held)
        for x in going:
            held -= values.pop(x).nbytes
    return {x: values[x] for x in outputs}, peak


# Ready to use:

OPS = {
    "add": np.add,
    "sub": np.subtract,
    "mul": np.multiply,
    "matmul": np.matmul,
    "relu": lambda a: np.maximum(a, 0),
}
