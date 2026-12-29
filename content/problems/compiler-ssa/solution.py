from collections import Counter
from collections.abc import Sequence
from operator import add, lt, mul, sub
from typing import NamedTuple


class Block(NamedTuple):
    steps: list[tuple]
    end: tuple


Program = dict[str, Block]


def predecessors(program: Program) -> dict[str, list[str]]:
    return {
        name: [p for p, block in program.items() if name in successors(block)]
        for name in program
    }


def dominators(program: Program) -> dict[str, set[str]]:
    before = predecessors(program)
    first = next(iter(program))
    found = {name: set(program) for name in program} | {first: {first}}
    changed = True
    while changed:
        changed = False
        for name in program:
            if name != first:
                new = {name} | set.intersection(*(found[p] for p in before[name]))
                changed |= new != found[name]
                found[name] = new
    return found


def frontiers(program: Program) -> dict[str, set[str]]:
    before, over = predecessors(program), dominators(program)
    return {
        d: {
            b
            for b in program
            if any(d in over[p] for p in before[b]) and (d == b or d not in over[b])
        }
        for d in program
    }


def to_ssa(program: Program, params: Sequence[str] = ()) -> Program:
    edge, over = frontiers(program), dominators(program)
    writes: dict[str, set[str]] = {}
    for name, block in program.items():
        for variable, *_ in block.steps:
            writes.setdefault(variable, set()).add(name)
    phis: dict[str, dict[str, dict]] = {name: {} for name in program}
    for variable, work in writes.items():
        while work:
            for b in edge[work.pop()]:
                if variable not in phis[b]:
                    phis[b][variable] = {}
                    work.add(b)

    children: dict[str, list[str]] = {name: [] for name in program}
    for name in program:
        if above := over[name] - {name}:
            children[max(above, key=lambda d: len(over[d]))].append(name)

    count: Counter[str] = Counter()
    result = {}

    def rename(name: str, newest: dict[str, str]) -> None:
        newest = dict(newest)

        def fresh(variable: str) -> str:
            count[variable] += 1
            newest[variable] = f"{variable}.{count[variable]}"
            return newest[variable]

        block, steps = program[name], []
        for variable in sorted(phis[name]):
            steps.append((fresh(variable), "phi", phis[name][variable]))
        for target, op, *args in block.steps:
            args = [newest.get(arg, arg) for arg in args]
            steps.append((fresh(target), op, *args))
        kind, value, *targets = block.end
        if kind != "jump":
            value = newest.get(value, value)
        result[name] = Block(steps, (kind, value, *targets))
        for after in successors(block):
            for variable, sources in phis[after].items():
                sources[name] = newest.get(variable)
        for child in children[name]:
            rename(child, newest)

    rename(next(iter(program)), {p: p for p in params})
    return {name: result[name] for name in program}


def successors(block: Block) -> list[str]:
    kind, *rest = block.end
    return {"jump": rest, "if": rest[1:], "return": []}[kind]


def run(program: Program, values: dict[str, int], limit: int = 10_000) -> int | None:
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
