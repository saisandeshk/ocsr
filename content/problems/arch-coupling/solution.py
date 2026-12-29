import ast
from collections import defaultdict


def uses(sources: dict[str, str]) -> dict[str, set[str]]:
    """Which of the modules each module imports."""
    used = {}
    for module, source in sources.items():
        names = set()
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, ast.Import):
                names |= {alias.name for alias in node.names}
            elif isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    names.add(_first_known(module, node, alias.name, sources))
        used[module] = {name for name in names if name in sources and name != module}
    return used


def _first_known(module, node, name, sources):
    """The module that is meant by `from ... import name`."""
    above = module.split(".")[: -node.level] if node.level else []
    base = ".".join(above + [node.module] if node.module else above)
    inside = f"{base}.{name}"
    return inside if inside in sources else base


def measure(used: dict[str, set[str]]) -> dict[str, tuple[int, int, float]]:
    """For each part, how many use it, how many it uses, and the instability."""
    incoming, outgoing = defaultdict(set), defaultdict(set)
    for a, b in _across(used):
        outgoing[part_of(a)].add(b)
        incoming[part_of(b)].add(a)
    result = {}
    for part in sorted({part_of(module) for module in used}):
        ins, outs = len(incoming[part]), len(outgoing[part])
        result[part] = ins, outs, outs / (ins + outs) if ins + outs else 0.0
    return result


def uphill(used: dict[str, set[str]]) -> list[tuple[str, str]]:
    """The pairs of parts in which the first one uses one that is less stable."""
    parts = {(part_of(a), part_of(b)) for a, b in _across(used)}
    numbers = measure(used)
    return sorted((a, b) for a, b in parts if numbers[a][2] < numbers[b][2])


def _across(used):
    """All uses that lead from one part to another."""
    return [(a, b) for a in used for b in used[a] if part_of(a) != part_of(b)]


# Ready to use:


def part_of(module: str) -> str:
    """The name of a module without its last piece."""
    return module.rpartition(".")[0]
