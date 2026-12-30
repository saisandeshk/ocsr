import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
perceptron_train, most_mistakes = mod.perceptron_train, mod.most_mistakes


def separable(seed, N=100, D=3, gap=0.3):
    rng = np.random.default_rng(seed)
    v = rng.normal(size=D)
    v, b = v / np.linalg.norm(v), 0.4
    X = rng.normal(size=(20 * N, D))
    X = X[np.abs(X @ v + b) > gap][:N]
    return X, np.where(X @ v + b > 0, 1, -1), v, b


def test_the_first_row_is_a_mistake_and_is_added():
    w, b, mistakes = perceptron_train(np.array([[2.0, 3.0]]), np.array([-1]), 1)
    assert w.tolist() == [-2, -3] and b == -1 and mistakes == 1
    assert type(b) is float and type(mistakes) is int


def test_four_rows_followed_by_hand():
    # (1, 0) yes: added. (0, 1) no: score 1, subtracted: w = (1, -1), b = 0.
    # (2, 1) yes: 1. (0, 3) no: -3.
    X, y = (
        np.array([[1.0, 0.0], [0.0, 1.0], [2.0, 1.0], [0.0, 3.0]]),
        np.array([1, -1, 1, -1]),
    )
    w, b, mistakes = perceptron_train(X, y, 10)
    assert w.tolist() == [1, -1] and b == 0 and mistakes == 2


def test_a_score_of_zero_is_a_mistake():
    # After (1,) yes: w = 1, b = 1. The row (-1,) has the score 0.
    w, b, mistakes = perceptron_train(np.array([[1.0], [-1.0]]), np.array([1, 1]), 1)
    assert w.tolist() == [0] and b == 2 and mistakes == 2


def test_it_separates_what_can_be_separated():
    for seed in range(4):
        X, y, _, _ = separable(seed)
        w, b, mistakes = perceptron_train(X, y, 1000)
        assert (y * (X @ w + b) > 0).all() and mistakes > 0


def test_the_limit_with_numbers_by_hand():
    # The rows (3, 1) and (-1, 1), v = (1, 0). R ** 2 = 10, the gap is 1.
    # The length of v does not matter.
    X, y = np.array([[3.0], [-1.0]]), np.array([1, -1])
    got = most_mistakes(X, y, np.array([1.0]), 0.0)
    assert got == pytest.approx(10) and most_mistakes(
        X, y, np.array([50.0]), 0.0
    ) == pytest.approx(10)
    # The longest row counts, however often it comes.
    X3, y3 = np.array([[3.0], [-1.0], [3.0]]), np.array([1, -1, 1])
    assert most_mistakes(X3, y3, np.array([1.0]), 0.0) == pytest.approx(10)
    # v = (1, -1): the scores are 2 and -2, and its length is the root of 2,
    # so the gap is too.
    assert (
        most_mistakes(X, y, np.array([1.0]), -1.0) == pytest.approx(10 / 2)
        and type(got) is float
    )


def test_the_mistakes_never_exceed_the_limit():
    for seed in range(5):
        X, y, w, b = separable(seed, gap=0.2)
        assert perceptron_train(X, y, 10_000)[2] <= most_mistakes(X, y, w, b)


def test_ten_times_the_rows_do_not_make_ten_times_the_mistakes():
    few, many = (perceptron_train(*separable(6, N=n)[:2], 1000)[2] for n in (200, 2000))
    assert many < 3 * few + 10


def test_exactly_one_of_two_is_never_learned():
    X, y = (
        np.array([[0.0, 0.0], [0.0, 1.0], [1.0, 0.0], [1.0, 1.0]]),
        np.array([-1, 1, 1, -1]),
    )
    mistakes = [perceptron_train(X, y, rounds)[2] for rounds in (50, 100, 200)]
    assert (
        mistakes[0] >= 50
        and mistakes[1] >= mistakes[0] + 50
        and mistakes[2] >= mistakes[1] + 100
    )


def test_the_rows_stay_as_they_are():
    X, y, _, _ = separable(7)
    copies = X.copy(), y.copy()
    perceptron_train(X, y, 5)
    assert np.array_equal(X, copies[0]) and np.array_equal(y, copies[1])
