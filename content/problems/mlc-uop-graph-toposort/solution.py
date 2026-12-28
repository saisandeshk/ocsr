Expr = int | str | tuple


def to_program(expr: Expr) -> list[tuple]:
    """The instructions that compute expr, each different one once,
    inputs before the operations that use them.

    expr: a whole number, a name, or (op, left, right) with op "+", "-" or "*".
    """
    program: list[tuple] = []
    known: dict[tuple, int] = {}

    def number(e: Expr) -> int:
        if isinstance(e, tuple):
            instruction = (e[0], number(e[1]), number(e[2]))
        else:
            instruction = ("load" if isinstance(e, str) else "const", e)
        if instruction not in known:
            known[instruction] = len(program)
            program.append(instruction)
        return known[instruction]

    number(expr)
    return program


def run(program: list[tuple], values: dict[str, int]) -> int:
    """The result of the last instruction. values: a number for each variable."""
    done: list[int] = []
    for op, *inputs in program:
        if op == "const":
            done.append(inputs[0])
        elif op == "load":
            done.append(values[inputs[0]])
        else:
            a, b = done[inputs[0]], done[inputs[1]]
            done.append(a + b if op == "+" else a - b if op == "-" else a * b)
    return done[-1]
