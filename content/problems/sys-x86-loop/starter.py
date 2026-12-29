import re

from _load import load_solution

_codes = load_solution("sys-condition-codes")
flags, taken = _codes.flags, _codes.taken

Values = dict[str, int]


def address(operand: str, registers: Values) -> int:
    """The address of an operand like 8(%rdi,%rsi,4)."""
    ...


def execute(
    line: str, registers: Values, memory: dict[int, int], codes: Values
) -> None:
    """Does one instruction that is no jump, and changes what it changes."""
    ...


def run(
    program: str, registers: Values, memory: dict[int, int], limit: int = 10_000
) -> int:
    """Runs a listing from its first line to a ret. Returns the number of
    instructions that were run."""
    ...


# Ready to use:

FULL = 1 << 64
NAMES = "rax rbx rcx rdx rsi rdi rbp rsp r8 r9 r10 r11 r12 r13 r14 r15".split()


def new_registers(**values: int) -> Values:
    """All 16 registers: these values as patterns of 64 bits, and 0 for the others."""
    return {name: values.get(name, 0) % FULL for name in NAMES}


def parts(line: str) -> tuple[str, list[str]]:
    """The name of an instruction and its operands."""
    name, *rest = line.split(None, 1)
    return name, re.findall(r"[^\s,(]*\([^)]*\)|[^\s,]+", rest[0]) if rest else []
