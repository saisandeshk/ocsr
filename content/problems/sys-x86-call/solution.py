from _load import load_solution

_loop = load_solution("sys-x86-loop")
execute, parts, new_registers = _loop.execute, _loop.parts, _loop.new_registers
taken = load_solution("sys-condition-codes").taken

Values = dict[str, int]

END = 1 << 40  # the address to which the first function returns


def push(registers: Values, memory: dict[int, int], value: int) -> None:
    """Puts a value on top of the stack, and moves %rsp."""
    registers["rsp"] -= 8
    memory[registers["rsp"]] = value


def pop(registers: Values, memory: dict[int, int]) -> int:
    """Takes the value from the top of the stack, and moves %rsp."""
    value = memory[registers["rsp"]]
    registers["rsp"] += 8
    return value


def run(
    program: str,
    start: str,
    registers: Values,
    memory: dict[int, int],
    limit: int = 100_000,
) -> int:
    """Calls the function at a label and runs until it returns.
    Gives the number of bytes that the stack had at its deepest."""
    lines, labels = [], {}
    for line in filter(None, map(str.strip, program.splitlines())):
        if line.endswith(":"):
            labels[line[:-1]] = len(lines)
        else:
            lines.append(line)
    codes = dict.fromkeys(("CF", "ZF", "SF", "OF"), 0)
    top = registers["rsp"]
    push(registers, memory, END)
    at, lowest = labels[start], registers["rsp"]

    for _ in range(limit):
        line = lines[at]
        name, operands = parts(line)
        at += 1
        match name:
            case "ret":
                at = pop(registers, memory)
                if at == END:
                    return top - lowest
            case "call":
                push(registers, memory, at)
                at = labels[operands[0]]
            case "pushq":
                execute(f"movq {operands[0]}, %held", registers, memory, codes)
                push(registers, memory, registers.pop("held"))
            case "popq":
                registers["held"] = pop(registers, memory)
                execute(f"movq %held, {operands[0]}", registers, memory, codes)
                del registers["held"]
            case "jmp":
                at = labels[operands[0]]
            case _ if name.startswith("j"):
                if taken(name, codes):
                    at = labels[operands[0]]
            case _:
                execute(line, registers, memory, codes)
        lowest = min(lowest, registers["rsp"])
    raise TimeoutError(f"no end after {limit} instructions")
