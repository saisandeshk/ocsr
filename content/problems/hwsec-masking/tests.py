from itertools import product

from _load import load_solution

mod = load_solution(__file__)
wires, leaky, masked_and = mod.wires, mod.leaky, mod.masked_and


def test_each_gate_adds_one_wire():
    for a, b in product((0, 1), repeat=2):
        assert wires([("xor", 0, 1), ("and", 0, 1)], [a, b]) == [a, b, a ^ b, a & b]


def test_gates_can_use_what_earlier_gates_made():
    gates = [("xor", 0, 1), ("and", 3, 2), ("xor", 4, 4), ("and", 3, 3)]
    assert wires(gates, [1, 0, 1]) == [1, 0, 1, 1, 1, 0, 1]
    assert wires([], [1, 0]) == [1, 0]


def test_the_lists_that_are_passed_in_stay():
    gates, inputs = [("xor", 0, 1)], [1, 1]
    wires(gates, inputs)
    leaky(gates, 1, 0)
    assert gates == [("xor", 0, 1)] and inputs == [1, 1]


def test_a_share_by_itself_says_nothing():
    assert leaky([], 1, 0) == [] and leaky([], 3, 2) == []
    assert leaky([("xor", 0, 0), ("and", 1, 1)], 1, 0) == []


def test_two_shares_together_are_the_secret():
    assert leaky([("xor", 0, 1)], 1, 0) == [2]
    assert leaky([("and", 0, 1)], 1, 0) == [2]
    # Shares of two different secrets are harmless.
    assert leaky([("xor", 0, 3), ("and", 1, 2), ("and", 0, 2)], 2, 0) == []


def test_a_wire_can_leak_less_than_the_whole_secret():
    # a1 AND b, made of two harmless products: 0 for b = 0, a coin for b = 1.
    gates = [("and", 1, 2), ("and", 1, 3), ("xor", 4, 5)]
    assert leaky(gates, 2, 0) == [6]


def test_a_random_bit_hides_what_it_is_added_to():
    gates = [("xor", 2, 0), ("xor", 3, 1), ("xor", 4, 2)]
    assert leaky(gates, 1, 1) == [5]
    # A product with it hides only half of the time.
    assert leaky([("xor", 0, 1), ("and", 3, 2)], 1, 1) == [3, 4]


def test_several_secrets_and_random_bits_keep_their_order():
    # Inputs: a0 a1 b0 b1 c0 c1 r s, so 7 is s and 4, 5 are the shares of c.
    gates = [("xor", 4, 5), ("xor", 6, 7), ("xor", 9, 8), ("xor", 0, 6), ("xor", 11, 1)]
    assert leaky(gates, 3, 2) == [8]
    assert leaky(gates + [("xor", 12, 6)], 3, 2) == [8, 13]


def test_the_masked_and_is_correct():
    gates = masked_and()
    for a0, a1, b0, b1, r in product((0, 1), repeat=5):
        *_, c0, c1 = wires(gates, [a0, a1, b0, b1, r])
        assert c0 ^ c1 == (a0 ^ a1) & (b0 ^ b1)


def test_no_wire_of_the_masked_and_leaks():
    gates = masked_and()
    assert 0 < len(gates) <= 12 and {g[0] for g in gates} <= {"xor", "and"}
    for at, (_, i, j) in enumerate(gates):
        assert 0 <= i < 5 + at and 0 <= j < 5 + at
    # Counted once more here, without the solution.
    ones = {}
    for a0, a1, b0, b1, r in product((0, 1), repeat=5):
        values = [a0, a1, b0, b1, r]
        for kind, i, j in gates:
            x, y = values[i], values[j]
            values.append(x ^ y if kind == "xor" else x & y)
        seen = ones.setdefault((a0 ^ a1, b0 ^ b1), [0] * len(values))
        for i, v in enumerate(values):
            seen[i] += v
    assert len({tuple(seen) for seen in ones.values()}) == 1
    assert leaky(gates, 2, 1) == []
