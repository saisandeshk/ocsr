import numpy as np

from _load import load_solution

_module = load_solution(__file__)
importance = _module.importance


def _random(N=2000, d=3, seed=0):
    rng = np.random.default_rng(seed)
    return rng, rng.normal(size=(N, d)) * [1.0, 2.0, 0.5][:d]


def test_an_unused_column_has_no_importance():
    _, X = _random()
    got = importance(lambda rows: rows[:, 1], X, X[:, 1], 3, seed=0)
    assert got.shape == (3,) and got[0] == 0 and got[2] == 0 and got[1] > 1


def test_the_size_follows_weight_and_spread():
    # 2 w^2 Var(x), with the variances 1, 4 and 1/4: 18, 2 and 8 times these.
    rng, X = _random(seed=1)
    y = 3 * X[:, 0] - X[:, 1] + 2 * X[:, 2] + rng.normal(size=2000)
    got = importance(lambda rows: rows @ [3.0, -1.0, 2.0], X, y, 20, seed=1)
    assert np.allclose(got, [18, 8, 2], rtol=0.15)


def test_the_error_that_was_there_is_subtracted():
    _, X = _random(seed=2)
    got = importance(lambda rows: rows[:, 0], X, X[:, 0] + 100, 5, seed=2)
    assert np.allclose(got, [2 * X[:, 0].var(), 0, 0], atol=0.2)


def test_a_column_that_only_harms():
    # The model turned the sign around: shuffling makes it better.
    _, X = _random(seed=3)
    assert importance(lambda rows: -rows[:, 0], X, X[:, 0], 3, seed=3)[0] < -1


def test_only_one_column_is_out_of_order():
    X = np.arange(40.0).reshape(10, 4)
    seen = []

    def predict(rows):
        seen.append(rows.copy())
        return rows[:, 0]

    importance(predict, X, X[:, 0], 6, seed=4)
    changed = []
    for rows in seen:
        moved = [j for j in range(4) if not np.array_equal(rows[:, j], X[:, j])]
        assert len(moved) <= 1 and np.array_equal(np.sort(rows, axis=0), X)
        changed += moved
    assert set(changed) == {0, 1, 2, 3} and len(changed) >= 20


def test_several_shuffles_calm_the_result():
    _, X = _random(N=30, d=1, seed=5)
    few = [
        importance(lambda rows: rows[:, 0], X, X[:, 0], 1, seed=s)[0] for s in range(60)
    ]
    many = [
        importance(lambda rows: rows[:, 0], X, X[:, 0], 25, seed=s)[0]
        for s in range(60)
    ]
    assert np.std(many) < np.std(few) / 3 and np.isclose(
        np.mean(many), 2 * X.var(), rtol=0.05
    )


def test_the_seed_decides_and_the_table_stays():
    _, X = _random(N=50, seed=6)
    before = X.copy()
    a, b, c = (
        importance(lambda rows: rows.sum(axis=1), X, X[:, 0], 2, seed=s)
        for s in (1, 1, 2)
    )
    assert (
        np.array_equal(a, b) and not np.array_equal(a, c) and np.array_equal(X, before)
    )
