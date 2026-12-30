import numpy as np

from _load import load_solution

mod = load_solution(__file__)
fake_round, backward, train = mod.fake_round, mod.fake_round_backward, mod.train


def test_the_nearest_step_is_taken():
    got = fake_round(np.array([0.24, 0.26, -0.6, 0.0]), 0.5)
    assert got.dtype == float and np.allclose(got, [0, 0.5, -0.5, 0])


def test_the_range_has_two_ends():
    assert np.allclose(fake_round(np.array([99.0, -99.0, 3.4]), 0.5), [3.5, -3.5, 3.5])
    assert np.allclose(fake_round(np.array([99.0, -99.0]), 1.0, levels=1), [1, -1])


def test_the_gradient_passes_inside_of_the_range():
    grad = np.array([1.0, -2.0, 3.0, 4.0])
    x = np.array([0.1, 7.0, 7.01, -50.0])
    assert np.allclose(backward(grad, x, 1.0), [1, -2, 0, 0])


def test_no_steps_only_round_the_weights():
    assert train(
        np.array([0.6, -2.2]), np.ones((3, 2)), np.ones(3), 1.0, 0.1, 0
    ).tolist() == [1, -2]


def test_small_steps_add_up_to_a_stair():
    # The gradient is -2 * (3 - w) with the rounded w,
    # so the fine weight climbs by 0.06, then by less.
    w, X, y = np.zeros(1), np.array([[1.0]]), np.array([3.0])
    assert train(w, X, y, 1.0, 0.01, 8).tolist() == [0] and train(
        w, X, y, 1.0, 0.01, 9
    ).tolist() == [1]
    assert train(w, X, y, 1.0, 0.01, 200).tolist() == [3]


def test_of_two_equally_good_weights_the_first_one_counts():
    # 0 and 1 are equally far from 0.5. The first step goes from 0.4 to 0.9.
    w, X, y = np.array([0.4]), np.array([[1.0]]), np.array([0.5])
    assert train(w, X, y, 1.0, 0.5, 1).tolist() == [0]


def test_weights_that_fit_are_found_exactly():
    rng = np.random.default_rng(0)
    X = rng.normal(size=(400, 5))
    w = np.array([0.5, -1.5, 0.0, 2.0, 3.5])
    assert np.allclose(train(np.zeros(5), X, X @ w, 0.5, 0.05, 400), w)


def test_it_beats_rounding_afterwards():
    rng = np.random.default_rng(1)
    a = rng.normal(size=(400, 1))
    X = a + 0.1 * rng.normal(size=(400, 4))
    w = np.array([1.4, 0.45, 0.3, 0.2])
    y = X @ w
    error = lambda v: np.mean((X @ v - y) ** 2)
    assert error(train(w, X, y, 1.0, 0.005, 300)) < 0.4 * error(fake_round(w, 1.0))


def test_more_steps_never_give_a_worse_answer():
    rng = np.random.default_rng(2)
    X = rng.normal(size=(100, 1)) + 0.2 * rng.normal(size=(100, 3))
    w = np.array([1.3, 0.45, -0.7])
    y = X @ w
    errors = [
        np.mean((X @ train(w, X, y, 1.0, 0.03, steps) - y) ** 2) for steps in range(40)
    ]
    assert np.all(np.diff(errors) <= 0) and errors[-1] < errors[0]


def test_a_target_out_of_reach_ends_at_the_last_step():
    X = np.ones((5, 1))
    assert train(np.zeros(1), X, np.full(5, 100.0), 1.0, 0.1, 300).tolist() == [7]


def test_nothing_that_was_passed_in_is_changed():
    w, X, y = np.array([0.3, 0.4]), np.ones((2, 2)), np.ones(2)
    train(w, X, y, 1.0, 0.1, 5)
    fake_round(w, 0.5)
    assert (
        w.tolist() == [0.3, 0.4]
        and np.array_equal(X, np.ones((2, 2)))
        and np.array_equal(y, np.ones(2))
    )
