import numpy as np

from _load import load_solution

mod = load_solution(__file__)
canonical, Kernels = mod.canonical, mod.Kernels

OPS = {"add": np.add, "sub": np.subtract, "mul": np.multiply}


class Compiler:
    """Remembers what it was asked for."""

    def __init__(self):
        self.asked = []

    def __call__(self, lines, shapes):
        self.asked.append((lines, shapes))
        made = {n for n, *_ in lines}
        inputs = sorted({x for _, _, *args in lines for x in args} - made)

        def kernel(*arrays):
            assert len(arrays) == len(inputs), (
                "the kernel gets the arrays that its lines read, and no others"
            )
            values = dict(zip(inputs, arrays))
            for n, op, *args in lines:
                values[n] = OPS[op](*(values[x] for x in args))
            return values[lines[-1][0]]

        return kernel


def test_names_become_numbers_in_the_order_they_turn_up():
    lines, order = canonical([("p", "mul", "x", "w"), ("y", "sub", "b", "p")])
    assert lines == ((2, "mul", 0, 1), (4, "sub", 3, 2)) and order == ["x", "w", "b"]


def test_a_name_that_is_read_twice_has_one_number():
    assert canonical([("y", "mul", "a", "a")]) == (((1, "mul", 0, 0),), ["a"])
    assert canonical([("y", "mul", "a", "b")]) == (((2, "mul", 0, 1),), ["a", "b"])


def test_other_names_need_no_other_kernel():
    compiler = Compiler()
    kernels = Kernels(compiler)
    a, b = np.array([5.0, 7.0]), np.array([1.0, 2.0])
    assert kernels.run([("y", "sub", "a", "b")], {"a": a, "b": b}).tolist() == [
        4.0,
        5.0,
    ]
    assert kernels.run([("z", "sub", "u", "v")], {"v": a, "u": b}).tolist() == [
        -4.0,
        -5.0,
    ]
    assert len(compiler.asked) == 1


def test_the_arrays_go_to_the_right_places():
    compiler = Compiler()
    kernels = Kernels(compiler)
    a, b = np.array([5.0]), np.array([1.0])
    inputs = {"a": a, "b": b}
    # The same names, read in the other order: the same kernel with the arrays
    # the other way around.
    assert kernels.run([("y", "sub", "a", "b")], inputs).tolist() == [4.0]
    assert kernels.run([("y", "sub", "b", "a")], inputs).tolist() == [-4.0]
    assert len(compiler.asked) == 1


def test_another_shape_or_type_is_compiled_anew():
    compiler = Compiler()
    kernels = Kernels(compiler)
    program = [("y", "add", "a", "a")]
    for x in (
        np.ones(3),
        np.ones(4),
        np.ones((3, 1)),
        np.ones(3, dtype=np.float32),
        np.zeros(3),
    ):
        assert kernels.run(program, {"a": x}).shape == x.shape
    assert len(compiler.asked) == 4
    assert compiler.asked[1][1] == (((4,), np.dtype(float)),)


def test_programs_that_differ_are_kept_apart():
    compiler = Compiler()
    kernels = Kernels(compiler)
    inputs = {"a": np.array([2.0]), "b": np.array([3.0]), "c": np.array([10.0])}
    chain = [("p", "mul", "a", "b"), ("y", "add", "p", "c")]
    other = [("p", "mul", "a", "b"), ("y", "add", "c", "p")]
    square = [("p", "mul", "a", "a"), ("y", "add", "p", "c")]
    assert [kernels.run(p, inputs).tolist() for p in (chain, other, square)] == [
        [16.0],
        [16.0],
        [14.0],
    ]
    assert len(compiler.asked) == 3


def test_what_the_program_does_not_read_makes_no_difference():
    compiler = Compiler()
    kernels = Kernels(compiler)
    program = [("y", "mul", "a", "b")]
    a, b = np.array([2.0]), np.array([3.0])
    kernels.run(program, {"a": a, "b": b})
    assert kernels.run(program, {"more": np.ones(9), "b": b, "a": a}).tolist() == [6.0]
    assert len(compiler.asked) == 1
