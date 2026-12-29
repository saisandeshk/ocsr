from collections.abc import Iterator, Set
from itertools import accumulate, count
from operator import add, mul, sub

from _load import load_solution

Instruction = tuple[str | None, str, tuple, tuple[int, ...]]
Graph = dict[str, set[str]]


def interference(program: list[Instruction]) -> Graph:
    graph: Graph = {line[0]: set() for line in program if line[0] is not None}
    for (target, op, args, _), live in zip(program, live_after(program)):
        if target is None:
            continue
        for other in live - {target} - set(args if op == "copy" else ()):
            graph[target].add(other)
            graph[other].add(target)
    return graph


def color(
    graph: Graph, k: int, keep: Set[str] = frozenset()
) -> tuple[dict[str, int], set[str]]:
    left = {v: set(near) for v, near in graph.items()}
    order = []
    while left:
        few = (v for v in left if len(left[v]) < k)
        costly = max(left, key=lambda v: (v not in keep, len(left[v])))
        v = next(few, costly)
        for other in left.pop(v):
            left[other].remove(v)
        order.append(v)
    colors: dict[str, int] = {}
    for v in reversed(order):
        taken = {colors[other] for other in graph[v] if other in colors}
        if free := set(range(k)) - taken:
            colors[v] = min(free)
    return colors, graph.keys() - colors.keys()


def spill(
    program: list[Instruction], slots: dict[str, int], fresh: Iterator[str]
) -> list[Instruction]:
    """returns: the program with loads and stores around each use of these variables"""
    groups = []
    for target, op, args, following in program:
        names = {a: next(fresh) for a in dict.fromkeys(args) if a in slots}
        group = [(name, "load", (slots[a],)) for a, name in names.items()]
        args = tuple(names.get(a, a) for a in args)
        if target in slots:
            name = next(fresh)
            group += [(name, op, args), (None, "store", (slots[target], name))]
        else:
            group.append((target, op, args))
        groups.append((group, following))
    starts = [0, *accumulate(len(group) for group, _ in groups)]
    result: list[Instruction] = []
    for group, following in groups:
        for line in group[:-1]:
            result.append((*line, (len(result) + 1,)))
        result.append((*group[-1], tuple(starts[i] for i in following)))
    return result


def allocate(program: list[Instruction], k: int) -> list[Instruction]:
    short: set[str] = set()

    def names() -> Iterator[str]:
        for i in count():
            short.add(f"short {i}")
            yield f"short {i}"

    fresh, slots = names(), count()
    while True:
        colors, spilled = color(interference(program), k, short)
        if not spilled:
            break
        program = spill(program, dict(zip(sorted(spilled), slots)), fresh)
    register = {v: f"r{c}" for v, c in colors.items()}
    return [
        (register.get(target), op, tuple(register.get(a, a) for a in args), following)
        for target, op, args, following in program
    ]


def live_after(program: list[Instruction]) -> list[set[str]]:
    reads = [tuple(a for a in args if isinstance(a, str)) for _, _, args, _ in program]
    steps = [(line[0], names, line[3]) for line, names in zip(program, reads)]
    return load_solution("analysis-live-variables").live_after(steps)


def run(program: list[Instruction], params: list[int]) -> tuple[int, int]:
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
