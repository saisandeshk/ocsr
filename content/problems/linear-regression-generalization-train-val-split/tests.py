import numpy as np

from _load import load_solution

mod = load_solution(__file__)
train_val_split, errors = mod.train_val_split, mod.errors
ROWS = np.arange(20.0).reshape(10, 2)
LABELS = np.arange(10) * 2  # row i begins with 2 * i, and has the label 2 * i


def by_heart(X, y):
    return lambda new: y[((new[:, None] - X) ** 2).sum(axis=2).argmin(axis=1)]


def test_the_parts_have_the_right_sizes():
    # 0.27 of ten rows are 2.7, and that is rounded to 3.
    for fraction, n_val in ((0.2, 2), (0.5, 5), (0.33, 3), (0.27, 3)):
        X, y, X_val, y_val = train_val_split(ROWS, LABELS, fraction, seed=0)
        assert X.shape == (10 - n_val, 2) and y.shape == (10 - n_val,)
        assert X_val.shape == (n_val, 2) and y_val.shape == (n_val,)


def test_the_fraction_is_a_fifth_if_nothing_is_said():
    assert len(train_val_split(ROWS, LABELS)[2]) == 2


def test_each_row_is_on_one_side_with_its_own_label():
    X, y, X_val, y_val = train_val_split(ROWS, LABELS, 0.3, seed=1)
    assert np.array_equal(X[:, 0], y) and np.array_equal(X_val[:, 0], y_val)
    assert sorted([*y, *y_val]) == LABELS.tolist()


def test_the_validation_rows_come_first_in_the_order():
    order = np.random.default_rng(7).permutation(10)
    _, y, _, y_val = train_val_split(ROWS, LABELS, 0.4, seed=7)
    assert np.array_equal(y_val, LABELS[order[:4]]) and np.array_equal(
        y, LABELS[order[4:]]
    )


def test_the_model_never_sees_the_validation_rows():
    seen = []

    def fit(X, y):
        seen.append((X.copy(), y.copy()))
        return lambda new: np.zeros(len(new), dtype=int)

    errors(fit, ROWS, LABELS, 0.3, seed=2)
    X, y, _, _ = train_val_split(ROWS, LABELS, 0.3, seed=2)
    assert (
        len(seen) == 1
        and np.array_equal(seen[0][0], X)
        and np.array_equal(seen[0][1], y)
    )


def test_the_two_errors_come_in_their_order():
    # Every answer is 1. Of the labels, only row 4 is not.
    labels = np.ones(10, dtype=int)
    labels[4] = 0
    order = np.random.default_rng(3).permutation(10)
    got = errors(
        lambda X, y: lambda new: np.ones(len(new), dtype=int), ROWS, labels, 0.2, seed=3
    )
    assert got == ((0.0, 0.5) if 4 in order[:2] else (0.125, 0.0)) and [
        type(v) for v in got
    ] == [float, float]


def test_by_heart_the_coin_looks_as_good_as_the_rule():
    rng = np.random.default_rng(4)
    X = rng.random((600, 2))
    rule, coin = (X[:, 0] > 0.5).astype(int), rng.integers(0, 2, size=600)
    seen_rule, new_rule = errors(by_heart, X, rule, seed=0)
    seen_coin, new_coin = errors(by_heart, X, coin, seed=0)
    assert seen_rule == seen_coin == 0 and new_rule < 0.08 and 0.38 < new_coin < 0.62


def test_the_data_stay_as_they_are():
    X, y = ROWS.copy(), LABELS.copy()
    train_val_split(X, y, seed=0)
    errors(by_heart, X, y, seed=0)
    assert np.array_equal(X, ROWS) and np.array_equal(y, LABELS)
