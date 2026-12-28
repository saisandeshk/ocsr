import numpy as np
from solution import count

rng = np.random.default_rng(0)


def test_a_sum_of_two_arrays_is_one_operation_for_each_entry():
    result, work = count(lambda a, b: a + b, np.ones((3, 4)), np.ones(4))
    np.testing.assert_array_equal(result, np.full((3, 4), 2))
    assert work == 12


def test_a_product_counts_a_multiplication_and_an_addition_each():
    A, B = rng.normal(size=(5, 7)), rng.normal(size=(7, 2))
    result, work = count(lambda a, b: a @ b, A, B)
    np.testing.assert_allclose(result, A @ B)
    assert work == 2 * 5 * 7 * 2


def test_a_batch_of_products_counts_all_of_them():
    assert (
        count(lambda a, b: a @ b, np.ones((3, 2, 4)), np.ones((3, 4, 5)))[1]
        == 2 * 3 * 2 * 4 * 5
    )


def test_steps_that_follow_each_other_are_all_seen():
    # 6 products, 6 exponentials, and a last sum over all: 5 additions
    result, work = count(lambda x: np.exp(x * 2).sum(), np.zeros((2, 3)))
    assert float(result) == 6 and work == 6 + 6 + 5


def test_a_sum_over_an_axis_leaves_its_results_out():
    assert count(lambda x: x.sum(axis=0), np.ones((4, 3)))[1] == 9
    assert count(lambda x: x.max(axis=1, keepdims=True), np.ones((4, 3)))[1] == 8


def test_moving_numbers_is_free():
    result, work = count(lambda x: x.T.reshape(2, 6)[1], np.arange(12).reshape(3, 4))
    np.testing.assert_array_equal(
        result, np.arange(12).reshape(3, 4).T.reshape(2, 6)[1]
    )
    assert work == 0


def test_numbers_that_are_not_counted_can_take_part():
    W = np.ones((4, 4))
    # The weights are no counted array, and the input stands on the right
    assert count(lambda x: W @ x + 1.0, np.ones((4, 2)))[1] == 2 * 4 * 4 * 2 + 8


def test_a_change_in_place_counts_and_does_not_leak_out():
    def f(x):
        x += 1
        x *= 3
        return x

    x = np.ones(5)
    result, work = count(f, x)
    np.testing.assert_array_equal(result, 6)
    np.testing.assert_array_equal(x, 1)
    assert work == 10


def test_the_result_is_an_ordinary_array():
    result, _ = count(lambda x: x * 2, np.ones(3))
    assert type(result) is np.ndarray


def test_every_count_begins_at_zero():
    f = lambda x: x + x
    assert [count(f, np.ones(4))[1] for _ in range(3)] == [4, 4, 4]


def test_the_formula_for_attention():
    def attention(x):
        scores = x @ x.T
        e = np.exp(scores - scores.max(axis=1, keepdims=True))
        return e / e.sum(axis=1, keepdims=True) @ x

    T, d = 20, 6
    products = 2 * T * T * d + 2 * T * T * d
    each = 3 * T * T + 2 * T * (T - 1)
    assert count(attention, rng.normal(size=(T, d)))[1] == products + each
