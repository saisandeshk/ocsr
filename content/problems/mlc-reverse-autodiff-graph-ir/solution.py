import numpy as np


def backward(
    program: list[tuple], loss: str, wanted: list[str]
) -> tuple[list[tuple], dict[str, str | None]]:
    """The lines that compute the gradient of the loss for each wanted name,
    and in which line each one stands.

    They are to run after the program.
    A name on which the loss does not depend has None.
    """
    moved = set(wanted)
    for name, _, *args in program:
        if moved.intersection(args):
            moved.add(name)

    lines: list[tuple] = []
    gradient: dict[str, str] = {}

    def write(op: str, *args: str) -> str:
        lines.append((f"%{len(program) + len(lines)}", op, *args))
        return lines[-1][0]

    if loss in moved:
        gradient[loss] = write("ones", loss)
    for name, op, *args in reversed(program):
        if name not in gradient or op in ("step", "ones"):
            continue
        g = gradient[name]
        for k, x in enumerate(args):
            if x not in moved:
                continue
            if op == "mul":
                part = write("mul", g, args[1 - k])
            elif op == "exp":
                part = write("mul", g, name)
            elif op == "relu":
                part = write("mul", g, write("step", x))
            elif op == "neg" or (op == "sub" and k == 1):
                part = write("neg", g)
            else:
                part = g
            gradient[x] = write("add", gradient[x], part) if x in gradient else part
    return lines, {x: gradient.get(x) for x in wanted}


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
