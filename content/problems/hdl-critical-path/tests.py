import itertools
import random

import pytest

from _load import load_solution

mod = load_solution(__file__)
settle, critical_path, ripple_adder = mod.settle, mod.critical_path, mod.ripple_adder

ONE = {"not": 1, "and": 1, "or": 1, "xor": 1}
SLOW = {"not": 1, "and": 2, "or": 3, "xor": 5}


def add(bits, a, b, carry=0):
    """The sum that the adder gives, with its last carry on top."""
    inputs = {f"a{i}": a >> i & 1 for i in range(bits)}
    inputs |= {f"b{i}": b >> i & 1 for i in range(bits)} | {"c0": carry}
    wires = settle(ripple_adder(bits), inputs)
    names = [f"s{i}" for i in range(bits)] + [f"c{bits}"]
    return sum(wires[name] << i for i, name in enumerate(names))


def test_each_kind_of_gate_has_its_table():
    kinds = {"y": ("and", "a", "b"), "z": ("or", "a", "b"), "x": ("xor", "a", "b")}
    for a, b in itertools.product((0, 1), repeat=2):
        wires = settle(kinds | {"n": ("not", "a")}, {"a": a, "b": b})
        assert wires == {
            **{"a": a, "b": b, "y": a and b},
            **{"z": a or b, "x": int(a != b), "n": 1 - a},
        }


def test_the_order_of_the_list_means_nothing():
    gates = {
        "out": ("or", "left", "right"),
        "left": ("and", "a", "off"),
        "right": ("and", "b", "s"),
        "off": ("not", "s"),
    }
    for names in itertools.permutations(gates):
        mixed = {name: gates[name] for name in names}
        for a, b, s in itertools.product((0, 1), repeat=3):
            assert settle(mixed, {"a": a, "b": b, "s": s})["out"] == (b if s else a)


def test_the_adder_adds_all_small_numbers():
    for a, b, carry in itertools.product(range(8), range(8), (0, 1)):
        assert add(3, a, b, carry) == a + b + carry


def test_a_wide_adder_is_right_as_well():
    rng = random.Random(0)
    for _ in range(20):
        a, b = rng.getrandbits(64), rng.getrandbits(64)
        assert add(64, a, b) == a + b


def test_one_gate_after_the_other_adds_up():
    gates = {"y": ("not", "x"), "z": ("xor", "y", "a"), "x": ("and", "a", "b")}
    assert critical_path(gates, SLOW) == (8, ["a", "x", "y", "z"])


def test_a_gate_waits_for_its_latest_input():
    # The way through three quick gates is shorter than the one through a slow one.
    gates = {
        "n1": ("not", "a"),
        "n2": ("not", "n1"),
        "n3": ("not", "n2"),
        "x": ("xor", "a", "b"),
        "out": ("and", "n3", "x"),
    }
    assert critical_path(gates, SLOW) == (7, ["a", "x", "out"])
    assert critical_path(gates, ONE) == (4, ["a", "n1", "n2", "n3", "out"])


def test_the_latest_wire_need_not_be_the_last_in_the_list():
    gates = {"slow": ("xor", "a", "b"), "quick": ("not", "a")}
    assert critical_path(gates, SLOW) == (5, ["a", "slow"])


def test_of_equal_ways_the_first_one_named_is_taken():
    gates = {"p": ("and", "b", "a"), "q": ("and", "a", "b"), "r": ("or", "q", "p")}
    assert critical_path(gates, ONE) == (2, ["a", "q", "r"])
    assert critical_path({"p": gates["p"], "q": gates["q"]}, ONE) == (1, ["b", "p"])


def test_the_carry_makes_the_time_of_an_adder_grow():
    # Two gates for each place that the carry goes through, and one more.
    for bits in (1, 2, 8, 64):
        time, path = critical_path(ripple_adder(bits), ONE)
        assert time == 2 * bits + 1 and path[0] == "a0" and path[-1] == f"c{bits}"


def test_a_long_chain_of_gates_is_no_problem():
    gates = {f"w{i + 1}": ("not", f"w{i}") for i in range(20_000)}
    assert settle(gates, {"w0": 1})["w20000"] == 1
    time, path = critical_path(gates, ONE)
    assert time == 20_000 and len(path) == 20_001


def test_a_ring_of_gates_never_settles():
    ring = {"p": ("not", "r"), "q": ("not", "p"), "r": ("not", "q")}
    with pytest.raises(ValueError):
        settle(ring, {})
    with pytest.raises(ValueError):
        critical_path({"q": ("or", "a", "q")}, ONE)


def test_what_is_passed_in_stays_as_it_was():
    gates, inputs = ripple_adder(2), {"a0": 1, "a1": 0, "b0": 1, "b1": 1, "c0": 0}
    before = dict(gates), list(gates), dict(inputs)
    settle(gates, inputs)
    critical_path(gates, ONE)
    assert (gates, list(gates), inputs) == before
