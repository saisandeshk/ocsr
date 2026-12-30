import tracemalloc

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
last_uses, run = mod.last_uses, mod.run

rng = np.random.default_rng(0)


def test_two_layers_give_the_right_numbers():
    x, w1, w2 = (
        rng.normal(size=(2, 3)),
        rng.normal(size=(3, 4)),
        rng.normal(size=(4, 5)),
    )
    program = [
        ("h", "matmul", "x", "w1"),
        ("a", "relu", "h"),
        ("y", "matmul", "a", "w2"),
    ]
    results, _ = run(program, {"x": x, "w1": w1, "w2": w2}, ["y"])
    assert list(results) == ["y"]
    np.testing.assert_allclose(results["y"], np.maximum(x @ w1, 0) @ w2)


def test_a_value_goes_after_the_last_line_that_reads_it():
    program = [
        ("a", "relu", "x"),
        ("b", "add", "a", "x"),
        ("c", "mul", "a", "b"),
        ("d", "sub", "c", "x"),
    ]
    assert last_uses(program, ["d"]) == [[], [], ["a", "b"], ["c"]]


def test_outputs_stay_and_unread_results_go_at_once():
    program = [("a", "relu", "x"), ("b", "add", "x", "x"), ("c", "mul", "a", "a")]
    assert last_uses(program, ["a", "c"]) == [[], ["b"], []]
    assert last_uses([], ["x"]) == []


def test_inputs_are_never_among_what_goes():
    program = [("a", "add", "x", "w"), ("b", "add", "a", "w")]
    inputs = {"x": np.ones(3), "w": np.ones(3)}
    assert last_uses(program, ["b"]) == [[], ["a"]]
    run(program, inputs, ["b"])
    assert sorted(inputs) == ["w", "x"]


def test_the_peak_counts_what_is_read_and_what_is_made():
    # 100 numbers of 8 bytes at a time: b is made while a is still there.
    program = [("a", "relu", "x"), ("b", "relu", "a"), ("c", "relu", "b")]
    assert run(program, {"x": np.ones(100)}, ["c"])[1] == 1600
    # Three at once: a waits for the last line.
    program[2] = ("c", "add", "b", "a")
    assert run(program, {"x": np.ones(100)}, ["c"])[1] == 2400


def test_results_of_different_sizes_are_counted_by_their_bytes():
    x = np.ones((10, 2), dtype=np.float32)
    program = [
        ("a", "matmul", "x", "up"),
        ("b", "matmul", "a", "down"),
        ("c", "matmul", "b", "wide"),
    ]
    inputs = {
        "x": x,
        "up": np.ones((2, 50), dtype=np.float32),
        "down": np.ones((50, 1), dtype=np.float32),
        "wide": np.ones((1, 20), dtype=np.float32),
    }
    # a has 500 numbers of 4 bytes, b has 10, and c has 200, when a is gone.
    assert run(program, inputs, ["c"])[1] == 2040


def test_several_outputs_are_returned():
    results, peak = run(
        [("a", "add", "x", "x"), ("b", "mul", "a", "a")],
        {"x": np.array([3.0])},
        ["b", "a"],
    )
    assert (
        results["a"].tolist() == [6.0]
        and results["b"].tolist() == [36.0]
        and peak == 16
    )


def test_the_memory_of_a_long_program_is_given_back():
    program = [(f"v{i + 1}", "relu", f"v{i}") for i in range(60)]
    x = np.ones(125_000)  # a megabyte
    tracemalloc.start()
    run(program, {"v0": x}, ["v60"])
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    assert peak < 3.5e6
