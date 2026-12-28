import numpy as np

from _load import load_solution

mod = load_solution(__file__)
replay = mod.replay
# Ten days with two rows each; every number says from which day it is.
X = np.repeat(np.arange(10.0), 2).reshape(10, 2, 1)
Y = X[:, :, 0].copy()


def spy(calls):
    """A fit that notes the days it is shown, and always predicts the newest label."""

    def fit(X, y):
        assert X.shape == (len(y), 1) and np.array_equal(X[:, 0], y)
        calls.append(sorted({int(d) for d in y}))
        assert np.all(np.diff(y) >= 0), "the days come in their order"
        return lambda X: np.full(len(X), y.max())

    return fit


def test_each_model_sees_the_newest_known_days():
    calls = []
    replay(X, Y, spy(calls), every=1, window=2, delay=1)
    assert calls == [[t - 2, t - 1] for t in range(2, 10)]


def test_labels_that_come_late_are_not_used_early():
    calls = []
    errors = replay(X, Y, spy(calls), every=1, window=2, delay=3)
    assert calls == [[t - 4, t - 3] for t in range(4, 10)]
    assert np.isnan(errors[:4]).all() and np.allclose(errors[4:], 9)


def test_a_model_stays_until_the_next_one_is_due():
    calls = []
    errors = replay(X, Y, spy(calls), every=4, window=1, delay=1)
    assert calls == [[0], [4], [8]]
    assert np.isnan(errors[0]) and np.allclose(
        errors[1:], [1, 4, 9, 16, 1, 4, 9, 16, 1]
    )


def test_no_model_before_enough_days_are_known():
    calls = []
    errors = replay(X, Y, spy(calls), every=1, window=9, delay=1)
    assert calls == [list(range(9))] and np.isnan(errors[:9]).all() and errors[9] == 1
    assert np.isnan(replay(X, Y, spy([]), every=1, window=5, delay=8)).all()


def test_a_delay_of_zero_would_know_today():
    errors = replay(X, Y, spy([]), every=1, window=1, delay=0)
    assert np.allclose(errors, 0)


def test_the_error_is_a_mean_over_the_rows_of_the_day():
    x = np.array([[[1.0], [2.0]], [[1.0], [3.0]]])
    y = np.array([[2.0, 4.0], [3.0, 9.0]])
    assert np.allclose(replay(x, y, mod.line, 1, 1, 1)[1], (1 + 9) / 2)


def test_in_a_moving_world_fresh_and_early_is_better():
    rng = np.random.default_rng(0)
    x = rng.normal(size=(80, 30, 2))
    y = (
        x[:, :, 0] * np.linspace(0, 3, 80)[:, None]
        - x[:, :, 1]
        + rng.normal(0, 0.1, (80, 30))
    )
    mean = lambda *rule: np.mean(replay(x, y, mod.line, *rule)[50:])
    assert mean(1, 5, 1) < mean(10, 5, 1) < mean(10, 40, 1) and mean(1, 5, 1) < mean(
        1, 5, 10
    )


def test_nothing_that_was_passed_in_is_changed():
    a, b = X.copy(), Y.copy()
    replay(a, b, mod.line, 1, 2, 1)
    assert np.array_equal(a, X) and np.array_equal(b, Y)
