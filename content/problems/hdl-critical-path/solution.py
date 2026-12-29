from graphlib import TopologicalSorter

Gates = dict[str, tuple[str, ...]]


def settle(gates: Gates, inputs: dict[str, int]) -> dict[str, int]:
    """The value of every wire, inputs included, once nothing changes any more.

    gates: the wire that a gate drives -> (kind, first input, ...).
    """
    wires = dict(inputs)
    for wire in in_order(gates):
        kind, *sources = gates[wire]
        a, b = wires[sources[0]], wires[sources[-1]]
        wires[wire] = {"not": 1 - a, "and": a & b, "or": a | b, "xor": a ^ b}[kind]
    return wires


def critical_path(gates: Gates, delays: dict[str, int]) -> tuple[int, list[str]]:
    """When the last wire is right, and the wires on the way that take so long,
    from an input to that last wire."""
    ready: dict[str, int] = {}
    before: dict[str, str] = {}
    for wire in in_order(gates):
        kind, *sources = gates[wire]
        before[wire] = max(sources, key=lambda s: ready.get(s, 0))
        ready[wire] = ready.get(before[wire], 0) + delays[kind]
    path = [max(gates, key=ready.get)]
    time = ready[path[0]]
    while path[-1] in before:
        path.append(before[path[-1]])
    return time, path[::-1]


def in_order(gates: Gates) -> list[str]:
    """The driven wires, each one behind those that it depends on."""
    graph = {wire: gate[1:] for wire, gate in gates.items()}
    return [wire for wire in TopologicalSorter(graph).static_order() if wire in gates]


# Ready to use:


def ripple_adder(bits: int) -> Gates:
    """A net list that adds a0, a1, ... and b0, b1, ... to s0, s1, ...
    The carry goes from c0 = 0 through c1, c2, ... to the last one."""
    gates: Gates = {}
    for i in range(bits):
        gates |= {
            f"s{i}": ("xor", f"half{i}", f"c{i}"),
            f"c{i + 1}": ("or", f"both{i}", f"pass{i}"),
            f"pass{i}": ("and", f"half{i}", f"c{i}"),
            f"both{i}": ("and", f"a{i}", f"b{i}"),
            f"half{i}": ("xor", f"a{i}", f"b{i}"),
        }
    return gates
