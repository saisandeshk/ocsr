import itertools
import operator

Gate = tuple[str, int] | tuple[str, int, int]
Circuit = tuple[list[Gate], list[int]]
Clause = tuple[int, ...]

KINDS = {
    "and": operator.and_,
    "or": operator.or_,
    "xor": operator.xor,
    "not": operator.not_,
}


def to_clauses(inputs: int, gates: list[Gate]) -> list[Clause]:
    """Clauses that are all true exactly if each gate has the right output.

    The wires 1 … inputs come from outside, and each gate makes the next one.
    """
    clauses = []
    for out, (kind, *wires) in enumerate(gates, inputs + 1):
        for values in itertools.product([False, True], repeat=len(wires)):
            # "One of the wires has another value, or the output is this one."
            other = [-w if value else w for w, value in zip(wires, values)]
            clauses.append((*other, out if KINDS[kind](*values) else -out))
    return clauses


def find_difference(inputs: int, first: Circuit, second: Circuit) -> list[bool] | None:
    """An input for which the outputs of two circuits differ, or None if there is none.

    A circuit is (gates, outputs).
    """
    shift = len(first[0])
    moved = lambda w: w if w <= inputs else w + shift
    gates = first[0] + [(kind, *map(moved, wires)) for kind, *wires in second[0]]
    last = inputs + len(gates)
    gates += [("xor", a, moved(b)) for a, b in zip(first[1], second[1])]
    some = tuple(range(last + 1, inputs + len(gates) + 1))
    found = solve([*to_clauses(inputs, gates), some])
    if found is None:
        return None
    return [found.get(w, False) for w in range(1, inputs + 1)]


# Ready to use:


def adder(bits: int, join: str = "or") -> Circuit:
    """Adds the numbers on the wires 1 … bits and bits + 1 … 2 * bits, the lowest bit
    first. The outputs are the bits + 1 digits of the sum, the lowest first."""
    gates: list[Gate] = []

    def gate(*parts) -> int:
        gates.append(parts)
        return 2 * bits + len(gates)

    outputs, carry = [gate("xor", 1, bits + 1)], gate("and", 1, bits + 1)
    for i in range(2, bits + 1):
        one, both = gate("xor", i, bits + i), gate("and", i, bits + i)
        outputs.append(gate("xor", one, carry))
        carry = gate(join, both, gate("and", one, carry))
    return gates, [*outputs, carry]


def solve(clauses: list[Clause]) -> dict[int, bool] | None:
    """Values that make every clause true, or None. It sets the variable with the lowest
    number first and draws all conclusions before it goes on."""

    def search(left: list[Clause], known: dict[int, bool]) -> dict[int, bool] | None:
        while True:
            rest = []
            for clause in left:
                if any(known.get(abs(x)) == (x > 0) for x in clause):
                    continue
                rest.append(tuple({x for x in clause if abs(x) not in known}))
            if () in rest:
                return None
            alone = {c[0] for c in rest if len(c) == 1}
            if not alone:
                break
            if any(-x in alone for x in alone):
                return None
            known = known | {abs(x): x > 0 for x in alone}
            left = rest
        if not rest:
            return known
        v = min(abs(x) for c in rest for x in c)
        found = search(rest, known | {v: False})
        return found if found is not None else search(rest, known | {v: True})

    return search(clauses, {})
