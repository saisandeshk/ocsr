import copy
import random

from _load import load_solution

_module = load_solution(__file__)
traffic_apart = _module.traffic_apart
traffic_fused = _module.traffic_fused


def chain(k):
    return [(f"t{i + 1}", [f"t{i}"]) for i in range(k)]


def test_one_operation_has_nothing_to_fuse():
    ops = [("c", ["a", "b"])]
    assert traffic_apart(ops, 10) == 30
    assert traffic_fused(ops, {"c"}, 10) == 30


def test_a_chain_of_five():
    assert traffic_apart(chain(5), 8) == 80
    assert traffic_fused(chain(5), {"t5"}, 8) == 16


def test_fused_traffic_does_not_grow_with_the_chain():
    assert [traffic_fused(chain(k), {f"t{k}"}, 1) for k in (1, 2, 10, 50)] == [
        2,
        2,
        2,
        2,
    ]


def test_an_input_that_is_used_twice_is_read_once():
    ops = [("square", ["x", "x"]), ("out", ["square", "x"])]
    assert traffic_apart(ops, 1) == 2 + 3
    assert traffic_fused(ops, {"out"}, 1) == 2


def test_a_result_that_is_needed_later_is_written():
    assert traffic_fused(chain(4), {"t4", "t1", "t2"}, 5) == 20


def test_a_kept_result_is_not_read_back():
    # "a" is written for the backward pass, but the kernel has it at hand.
    ops = [("a", ["x"]), ("b", ["a"]), ("c", ["a", "b"])]
    assert traffic_fused(ops, {"a", "c"}, 1) == 3


def test_a_result_that_nobody_needs_costs_nothing_when_fused():
    ops = [("a", ["x"]), ("unused", ["a", "y"]), ("b", ["a"])]
    assert traffic_apart(ops, 2) == 14
    assert traffic_fused(ops, {"b"}, 2) == 6


def test_a_random_program_against_a_run_with_registers():
    rng = random.Random(0)
    for _ in range(50):
        names, ops = ["x", "y", "z"], []
        for i in range(rng.randint(1, 12)):
            ops.append((f"r{i}", rng.choices(names, k=rng.randint(1, 3))))
            names.append(f"r{i}")
        keep = set(rng.sample([r for r, _ in ops], rng.randint(1, len(ops))))
        registers, moved = set(), 0
        for result, inputs in ops:
            for name in inputs:
                moved += name not in registers
                registers.add(name)
            registers.add(result)
            moved += result in keep
        assert traffic_fused(ops, keep, 3) == 3 * moved


def test_whole_numbers_and_nothing_is_changed():
    ops, keep = [("b", ["a", "a"]), ("c", ["b"])], {"c"}
    before = copy.deepcopy((ops, keep))
    assert (
        type(traffic_apart(ops, 4)) is int and type(traffic_fused(ops, keep, 4)) is int
    )
    assert (ops, keep) == before
