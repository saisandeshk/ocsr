from collections.abc import Set
from operator import add, mul, sub

from _load import load_solution

Instruction = tuple[str | None, str, tuple, tuple[int, ...]]
Graph = dict[str, set[str]]


def interference(program: list[Instruction]) -> Graph:
    """returns: for each variable the variables that need another register"""
    ...


def color(
    graph: Graph, k: int, keep: Set[str] = frozenset()
) -> tuple[dict[str, int], set[str]]:
    """
    keep: variables that are given up last
    returns: a number below k for each variable, and those that got none
    """
    ...


def allocate(program: list[Instruction], k: int) -> list[Instruction]:
    """returns: a program that does the same with the names r0 to r(k-1) alone"""
    ...


# Ready to use:


def live_after(program: list[Instruction]) -> list[set[str]]:
    """returns: for each instruction the variables that may still be read after it"""
    reads = [tuple(a for a in args if isinstance(a, str)) for _, _, args, _ in program]
    steps = [(line[0], names, line[3]) for line, names in zip(program, reads)]
    return load_solution("analysis-live-variables").live_after(steps)


def run(program: list[Instruction], params: list[int]) -> tuple[int, int]:
    """returns: the result, and how many loads and stores there were"""
    values: dict[str, int] = {}
    memory: dict[int, int] = {}
    at = used = 0
    while True:
        target, op, args, following = program[at]
        x = [values[a] if isinstance(a, str) else a for a in args]
        if op == "return":
            return x[0], used
        at = following[0]
        used += op in ("load", "store")
        if op == "if<":
            at = following[0 if x[0] < x[1] else 1]
        elif op == "store":
            memory[x[0]] = x[1]
        elif op in ("param", "load"):
            values[target] = (params if op == "param" else memory)[x[0]]
        elif op == "copy":
            values[target] = x[0]
        else:
            values[target] = {"+": add, "-": sub, "*": mul}[op](*x)
