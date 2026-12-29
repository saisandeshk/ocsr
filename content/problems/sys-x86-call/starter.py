from _load import load_solution

_loop = load_solution("sys-x86-loop")
execute, parts, new_registers = _loop.execute, _loop.parts, _loop.new_registers
taken = load_solution("sys-condition-codes").taken

Values = dict[str, int]


def push(registers: Values, memory: dict[int, int], value: int) -> None:
    """Puts a value on top of the stack, and moves %rsp."""
    ...


def pop(registers: Values, memory: dict[int, int]) -> int:
    """Takes the value from the top of the stack, and moves %rsp."""
    ...


def run(
    program: str,
    start: str,
    registers: Values,
    memory: dict[int, int],
    limit: int = 100_000,
) -> int:
    """Calls the function at a label and runs until it returns.
    Gives the number of bytes that the stack had at its deepest."""
    ...


# Ready to use:

END = 1 << 40  # the address to which the first function returns
