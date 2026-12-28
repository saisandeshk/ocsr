import numpy as np

from _load import load_solution

_module = load_solution(__file__)
bootstrap_sample = _module.bootstrap_sample
train_random_forest = _module.train_random_forest
build_tree = load_solution("decision-trees-best-split-minimal-tree").build_tree


def noisy(n, seed):
    rng = np.random.default_rng(seed)
    X = rng.normal(size=(n, 2))
    return X, (X[:, 0] + rng.normal(scale=0.5, size=n) > 0).astype(int)


def test_a_sample_has_the_shapes_of_the_data():
    X, y = noisy(12, 0)
    rows, labels = bootstrap_sample(X, y, seed=1)
    assert rows.shape == (12, 2) and labels.shape == (12,)


def test_the_label_stays_with_its_row():
    X = np.arange(50.0)[:, None]
    rows, labels = bootstrap_sample(X, np.arange(50), seed=3)
    assert np.array_equal(rows[:, 0], labels)


def test_the_rows_are_put_back():
    X = np.arange(300.0)[:, None]
    seen = [
        len(np.unique(bootstrap_sample(X, np.arange(300), seed=s)[1])) / 300
        for s in range(20)
    ]
    assert abs(np.mean(seen) - 0.632) < 0.02


def test_a_seed_gives_the_same_sample_each_time():
    X, y = np.arange(6.0)[:, None], np.arange(6)
    assert bootstrap_sample(X, y, seed=0)[1].tolist() == [5, 3, 3, 1, 1, 0]
    assert bootstrap_sample(X, y, seed=0)[1].tolist() == [5, 3, 3, 1, 1, 0]


def test_a_generator_goes_on_where_it_was():
    X, y = np.arange(20.0)[:, None], np.arange(20)
    rng = np.random.default_rng(5)
    first, second = (
        bootstrap_sample(X, y, seed=rng)[1],
        bootstrap_sample(X, y, seed=rng)[1],
    )
    want = np.random.default_rng(5).integers(0, 20, size=40)
    assert np.array_equal(np.concatenate([first, second]), want)


def test_a_forest_has_as_many_trees_as_asked_for():
    X, y = noisy(30, 0)
    assert len(train_random_forest(X, y, n_trees=5, max_depth=2, seed=1)) == 5
    assert train_random_forest(X, y, n_trees=0, max_depth=2, seed=1) == []


def test_every_tree_has_a_sample_of_its_own():
    X, y = noisy(60, 2)
    trees = train_random_forest(X, y, n_trees=6, max_depth=3, seed=4)
    assert all(a != b for i, a in enumerate(trees) for b in trees[:i])


def test_the_samples_follow_each_other():
    X, y = noisy(40, 6)
    trees = train_random_forest(X, y, n_trees=3, max_depth=3, seed=0)
    rng = np.random.default_rng(0)
    assert trees == [build_tree(*bootstrap_sample(X, y, rng), 3) for _ in range(3)]
    assert trees[0] == build_tree(*bootstrap_sample(X, y, seed=0), 3)


def test_without_a_seed_each_forest_is_another_one():
    X, y = noisy(60, 7)
    assert train_random_forest(X, y, 2, 3) != train_random_forest(X, y, 2, 3)


def test_the_data_are_left_as_they_were():
    X, y = noisy(20, 8)
    before = X.copy(), y.copy()
    rows, labels = bootstrap_sample(X, y, seed=1)
    rows[:] = 0
    labels[:] = 0
    assert np.array_equal(X, before[0]) and np.array_equal(y, before[1])
