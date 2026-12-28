import numpy as np

from _load import load_solution

mod = load_solution(__file__)
shift_score = mod.shift_score


def first_column(X, y):
    """A classifier that has learned nothing: its score is the first column."""
    return lambda X: X[:, 0]


def test_two_sources_far_apart_are_always_told_apart():
    old, new = np.zeros((30, 2)), np.ones((40, 2))
    assert shift_score(old, new, first_column, np.random.default_rng(0)) == 1
    assert shift_score(new, old, first_column, np.random.default_rng(0)) == 0


def test_equal_scores_count_half():
    assert (
        shift_score(
            np.ones((20, 1)), np.ones((20, 1)), first_column, np.random.default_rng(0)
        )
        == 0.5
    )


def test_the_score_is_the_share_of_pairs():
    rng = np.random.default_rng(1)
    old, new = (
        rng.integers(0, 5, (25, 1)).astype(float),
        rng.integers(1, 6, (24, 1)).astype(float),
    )
    order = np.random.default_rng(2).permutation(49)[24:]
    a = [old[i, 0] for i in order if i < 25]
    b = [new[i - 25, 0] for i in order if i >= 25]
    want = np.mean([(y > x) + 0.5 * (y == x) for x in a for y in b])
    assert np.isclose(
        shift_score(old, new, first_column, np.random.default_rng(2)), want
    )


def test_the_classifier_learns_from_the_first_half_only():
    seen = {}

    def spy(X, y):
        seen["X"], seen["y"] = X, y

        def score(X):
            seen["test"] = X
            return X[:, 0]

        return score

    old, new = np.arange(41.0)[:, None], np.arange(100.0, 160)[:, None]
    shift_score(old, new, spy, np.random.default_rng(0))
    assert seen["X"].shape == (50, 1) and seen["test"].shape == (51, 1)
    assert np.array_equal(seen["y"], (seen["X"][:, 0] >= 100).astype(float))
    together = np.concatenate([seen["X"][:, 0], seen["test"][:, 0]])
    assert sorted(together) == sorted([*old[:, 0], *new[:, 0]])
    assert 0 < seen["y"].mean() < 1 and not np.all(np.diff(seen["X"][:, 0]) > 0), (
        "the rows are shuffled"
    )


def test_learning_by_heart_does_not_help():
    def by_heart(X, y):
        known = {row.tobytes(): t for row, t in zip(X, y)}
        return lambda X: np.array([known.get(row.tobytes(), 0.5) for row in X])

    rng = np.random.default_rng(3)
    assert (
        shift_score(rng.normal(size=(50, 3)), rng.normal(size=(50, 3)), by_heart, rng)
        == 0.5
    )


def test_the_same_source_looks_like_a_coin():
    rng = np.random.default_rng(4)
    got = [
        shift_score(*rng.normal(size=(2, 300, 3)), mod.fit_curved, rng)
        for _ in range(12)
    ]
    assert abs(np.mean(got) - 0.5) < 0.03


def test_a_change_between_two_columns_is_found():
    rng = np.random.default_rng(5)
    a, b = rng.normal(size=(2, 800))
    old = np.stack([a, 0.7 * a + 0.714 * b], axis=1)
    assert shift_score(old, rng.normal(size=(800, 2)), mod.fit_curved, rng) > 0.65
