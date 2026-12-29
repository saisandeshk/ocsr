import re

from _load import load_solution

_codes = load_solution("sys-condition-codes")
flags, taken = _codes.flags, _codes.taken

Values = dict[str, int]

FULL = 1 << 64
NAMES = "rax rbx rcx rdx rsi rdi rbp rsp r8 r9 r10 r11 r12 r13 r14 r15".split()


def new_registers(**values: int) -> Values:
    """All 16 registers: these values as patterns of 64 bits, and 0 for the others."""
    return {name: values.get(name, 0) % FULL for name in NAMES}


def parts(line: str) -> tuple[str, list[str]]:
    """The name of an instruction and its operands."""
    name, *rest = line.split(None, 1)
    return name, re.findall(r"[^\s,(]*\([^)]*\)|[^\s,]+", rest[0]) if rest else []


def address(operand: str, registers: Values) -> int:
    """The address of an operand like 8(%rdi,%rsi,4)."""
    offset, inside = operand.rstrip(")").split("(")
    base, index, scale, *_ = [p.strip(" %") for p in inside.split(",")] + ["", ""]
    total = int(offset or "0", 0) + registers.get(base, 0)
    return (total + registers.get(index, 0) * int(scale or 1)) % FULL


def execute(
    line: str, registers: Values, memory: dict[int, int], codes: Values
) -> None:
    """Does one instruction that is no jump, and changes what it changes."""

    def read(operand: str) -> int:
        if operand.startswith("$"):
            return int(operand[1:], 0) % FULL
        if operand.startswith("%"):
            return registers[operand[1:]]
        return memory[address(operand, registers)]

    def write(operand: str, value: int) -> None:
        if operand.startswith("%"):
            registers[operand[1:]] = value
        else:
            memory[address(operand, registers)] = value

    name, operands = parts(line)
    to = operands[-1] if operands else ""
    match name:
        case "movq":
            write(to, read(operands[0]))
        case "leaq":
            write(to, address(operands[0], registers))
        case "imulq":
            write(to, read(to) * read(operands[0]) % FULL)
        case "addq" | "subq" | "andq":
            result, new = flags(name[:3], read(to), read(operands[0]))
            write(to, result)
            codes.update(new)
        case "cmpq" | "testq":
            kind = "sub" if name == "cmpq" else "and"
            codes.update(flags(kind, read(to), read(operands[0]))[1])
        case "incq" | "decq":
            result, new = flags("add" if name == "incq" else "sub", read(to), 1)
            write(to, result)
            codes.update(new, CF=codes["CF"])
        case _:
            raise ValueError(f"no instruction {name}")


def run(
    program: str, registers: Values, memory: dict[int, int], limit: int = 10_000
) -> int:
    """Runs a listing from its first line to a ret. Returns the number of
    instructions that were run."""
    lines, labels = [], {}
    for line in filter(None, map(str.strip, program.splitlines())):
        if line.endswith(":"):
            labels[line[:-1]] = len(lines)
        else:
            lines.append(line)
    codes, at = dict.fromkeys(("CF", "ZF", "SF", "OF"), 0), 0
    for done in range(1, limit + 1):
        name, operands = parts(lines[at])
        at += 1
        if name == "ret":
            return done
        if name == "jmp" or name.startswith("j") and taken(name, codes):
            at = labels[operands[0]]
        elif not name.startswith("j"):
            execute(lines[at - 1], registers, memory, codes)
    raise TimeoutError(f"no ret after {limit} instructions")
