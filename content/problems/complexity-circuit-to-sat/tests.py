import copy
import itertools
import random

from _load import load_solution

mod = load_solution(__file__)
to_clauses, find_difference = mod.to_clauses, mod.find_difference

KINDS = {
    "and": lambda a, b: a and b,
    "or": lambda a, b: a or b,
    "xor": lambda a, b: a != b,
    "not": lambda a: not a,
}


def wires(values, gates):
    """What is on each wire, from wire 1 on."""
    on = list(values)
    for kind, *ins in gates:
        on.append(KINDS[kind](*(on[w - 1] for w in ins)))
    return on


def outputs(values, circuit):
    on = wires(values, circuit[0])
    return [on[w - 1] for w in circuit[1]]


def every(n):
    return itertools.product([False, True], repeat=n)


def all_true(clauses, on):
    return all(any(on[abs(x) - 1] == (x > 0) for x in c) for c in clauses)


def adder(bits, join="or"):
    gates = []

    def gate(*parts):
        gates.append(parts)
        return 2 * bits + len(gates)

    out, carry = [gate("xor", 1, bits + 1)], gate("and", 1, bits + 1)
    for i in range(2, bits + 1):
        one, both = gate("xor", i, bits + i), gate("and", i, bits + i)
        out.append(gate("xor", one, carry))
        carry = gate(join, both, gate("and", one, carry))
    return gates, [*out, carry]


def test_each_gate_allows_its_own_table_and_nothing_else():
    for kind in ("and", "or", "xor"):
        clauses = to_clauses(2, [(kind, 1, 2)])
        for on in every(3):
            assert all_true(clauses, on) == (on[2] == KINDS[kind](on[0], on[1])), kind
    clauses = to_clauses(1, [("not", 1)])
    assert [on for on in every(2) if all_true(clauses, on)] == [
        (False, True),
        (True, False),
    ]


def test_a_gate_with_the_same_wire_twice():
    for kind, want in (("and", lambda a: a), ("xor", lambda a: False)):
        clauses = to_clauses(1, [(kind, 1, 1)])
        assert all(all_true(clauses, on) == (on[1] == want(on[0])) for on in every(2))


def test_the_clauses_have_one_solution_for_each_input():
    gates = [("xor", 1, 3), ("not", 4), ("and", 2, 5), ("or", 6, 1)]
    clauses = to_clauses(3, gates)
    solutions = [on for on in every(7) if all_true(clauses, on)]
    assert solutions == sorted(tuple(wires(v, gates)) for v in every(3))


def test_the_clauses_are_few_and_short():
    gates = [("xor", 1, 2)] + [("xor", 30 + i, 2 + i) for i in range(1, 29)]
    clauses = to_clauses(30, gates)
    assert len(clauses) <= 4 * len(gates) and max(map(len, clauses)) <= 3
    assert {abs(x) for c in clauses for x in c} == set(range(1, 60))


def test_two_ways_to_write_the_same_circuit():
    # not (a and b), and (not a) or (not b)
    first = ([("and", 1, 2), ("not", 3)], [4])
    second = ([("not", 1), ("not", 2), ("or", 3, 4)], [5])
    assert find_difference(2, first, second) is None


def test_the_only_input_that_differs_is_found():
    # The two agree unless all three wires are 1.
    first = ([("and", 1, 2), ("and", 4, 3)], [5])
    second = ([("xor", 1, 1)], [4])
    assert find_difference(3, first, second) == [True, True, True]


def test_a_difference_in_the_last_output_only():
    first = ([("and", 1, 2), ("or", 1, 2)], [3, 1, 4])
    second = ([("xor", 1, 2), ("and", 2, 1)], [4, 1, 3])
    assert find_difference(2, first, second) == [True, True]


def test_an_output_can_be_an_input_wire():
    straight, crossed = ([], [1, 2]), ([], [2, 1])
    assert find_difference(2, straight, straight) is None
    a, b = find_difference(2, straight, crossed)
    assert a != b


def test_inputs_that_nothing_uses_have_a_value_too():
    found = find_difference(4, ([], [2]), ([("not", 2)], [5]))
    assert len(found) == 4 and all(type(v) is bool for v in found)


def test_a_cheaper_gate_in_an_adder():
    right = adder(3)
    assert find_difference(6, right, adder(3, "xor")) is None
    wrong = adder(3, "and")
    found = find_difference(6, right, wrong)
    assert outputs(found, right) != outputs(found, wrong)


def test_random_circuits_agree_with_trying_every_input():
    rng = random.Random(3)
    same = 0
    for _ in range(60):
        pair = []
        for size in (rng.randint(1, 5), rng.randint(1, 5)):
            gates = []
            for i in range(size):
                kind = rng.choice(["and", "or", "xor", "not"])
                count = 1 if kind == "not" else 2
                gates.append((kind, *(rng.randint(1, 3 + i) for _ in range(count))))
            pair.append((gates, [3 + size]))
        before = copy.deepcopy(pair)
        found = find_difference(3, *pair)
        assert pair == before
        if found is None:
            same += 1
            assert all(outputs(v, pair[0]) == outputs(v, pair[1]) for v in every(3))
        else:
            assert outputs(found, pair[0]) != outputs(found, pair[1])
    assert 0 < same < 60
