import ast
from pathlib import Path

import numpy as np
import pytest

from _load import load_solution

_module = load_solution(__file__)
matmul = _module.matmul


def check(shape_a, shape_b, want_shape):
    """Against NumPy's own product, on random numbers of these shapes."""
    rng = np.random.default_rng(0)
    a, b = rng.normal(size=shape_a), rng.normal(size=shape_b)
    got = matmul(a, b)
    assert np.shape(got) == want_shape
    assert np.allclose(got, a @ b)


def test_a_two_by_three_with_a_three_by_two():
    a = np.array([[1, 2, 3], [4, 5, 6]])
    b = np.array([[7, 8], [9, 10], [11, 12]])
    # By hand: 1*7 + 2*9 + 3*11 = 58, and so on.
    assert np.array_equal(matmul(a, b), [[58, 64], [139, 154]])


def test_three_lengths_that_all_differ():
    check((2, 3), (3, 5), (2, 5))
    check((4, 1), (1, 3), (4, 3))


def test_a_vector_on_the_right_is_a_column():
    assert np.array_equal(
        matmul(np.array([[1, 2], [3, 4], [5, 6]]), np.array([1, 10])), [21, 43, 65]
    )


def test_a_vector_on_the_left_is_a_row():
    assert np.array_equal(
        matmul(np.array([1, 10]), np.array([[1, 2, 3], [4, 5, 6]])), [41, 52, 63]
    )


def test_two_vectors_give_a_single_number():
    result = matmul(np.array([1.0, 2.0, 3.0]), np.array([4.0, 5.0, 6.0]))
    assert np.shape(result) == ()
    assert result == 32.0


def test_each_matrix_of_a_batch_has_its_partner():
    check((4, 2, 3), (4, 3, 5), (4, 2, 5))


def test_one_matrix_serves_the_whole_batch():
    check((4, 2, 3), (3, 5), (4, 2, 5))
    check((2, 3), (4, 3, 5), (4, 2, 5))


def test_the_leading_axes_broadcast():
    check((4, 1, 2, 3), (6, 3, 5), (4, 6, 2, 5))


def test_a_batch_with_a_vector():
    check((4, 2, 3), (3,), (4, 2))
    check((3,), (4, 3, 5), (4, 5))


@pytest.mark.parametrize(
    "a, b", [((2, 3), (2, 3)), ((3,), (4,)), ((2, 1), (3, 4)), ((2, 3), (1, 4))]
)
def test_lengths_that_do_not_fit_are_refused(a, b):
    with pytest.raises(ValueError):
        matmul(np.ones(a), np.ones(b))


def test_the_sum_is_written_out():
    nodes = list(ast.walk(ast.parse(Path(_module.__file__).read_text())))
    ready = {
        "matmul",
        "dot",
        "einsum",
        "tensordot",
        "inner",
        "vdot",
        "vecdot",
        "matvec",
        "vecmat",
        "linalg",
    }
    used = {n.attr for n in nodes if isinstance(n, ast.Attribute)} & ready
    used |= {"@" for n in nodes if isinstance(n, ast.MatMult)}
    assert not used, f"write the sum yourself, without {' and '.join(sorted(used))}"
