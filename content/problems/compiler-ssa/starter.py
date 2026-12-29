from collections.abc import Sequence
from operator import add, lt, mul, sub
from typing import NamedTuple


class Block(NamedTuple):
    steps: list[tuple]
    end: tuple


Program = dict[str, Block]


def dominators(program: Program) -> dict[str, set[str]]:
    """returns: for each block all blocks that every way to it passes, and itself"""
    ...


def frontiers(program: Program) -> dict[str, set[str]]:
    """returns: for each block the blocks at which its dominance ends"""
    ...


def to_ssa(program: Program, params: Sequence[str] = ()) -> Program:
    """
    params: the variables that have a value at the beginning
    returns: a new program that does the same, in which each name is written once
    """
    ...


# Ready to use:


def successors(block: Block) -> list[str]:
    """returns: the blocks that can come next"""
    kind, *rest = block.end
    return {"jump": rest, "if": rest[1:], "return": []}[kind]


def run(program: Program, values: dict[str, int], limit: int = 10_000) -> int | None:
    """returns: the result of the program, or None after more than limit blocks"""
    known: dict[str, int | None] = dict(values)
    operations = {"+": add, "-": sub, "*": mul, "<": lt, "set": lambda x: x}

    def value(arg):
        return known[arg] if isinstance(arg, str) else arg

    before, here = "", next(iter(program))
    for _ in range(limit):
        steps, end = program[here]
        chosen = {t: rest[0][before] for t, op, *rest in steps if op == "phi"}
        known |= {t: known.get(name) for t, name in chosen.items()}
        for target, op, *args in steps:
            if op != "phi":
                known[target] = int(operations[op](*map(value, args)))
        before = here
        match end:
            case "return", result:
                return value(result)
            case "jump", here:
                pass
            case _, condition, yes, no:
                here = yes if value(condition) else no
    return None
