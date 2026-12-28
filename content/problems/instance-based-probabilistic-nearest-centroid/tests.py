import numpy as np

from _load import load_solution

NearestCentroid = load_solution(__file__).NearestCentroid


def test_the_centroid_is_the_mean():
    model = NearestCentroid()
    model.learn(np.array([[1.0, 2.0], [3.0, 6.0], [9.0, 9.0]]), ["a", "a", "b"])
    assert model.centroid("a").tolist() == [2, 4] and model.centroid("b").tolist() == [
        9,
        9,
    ]


def test_the_nearest_centroid_gives_the_label():
    model = NearestCentroid()
    model.learn(np.array([[0.0], [10.0]]), [7, -1])
    assert model.predict(np.array([[4.0], [6.0], [-50.0]])) == [7, -1, 7]


def test_portions_and_order_make_no_difference():
    rng = np.random.default_rng(0)
    X, labels = rng.normal(size=(50, 3)), [str(v) for v in rng.integers(0, 4, size=50)]
    once, pieces = NearestCentroid(), NearestCentroid()
    once.learn(X, labels)
    order = rng.permutation(50)
    for part in np.split(order, [1, 2, 20, 47]):
        pieces.learn(X[part], [labels[i] for i in part])
    for name in set(labels):
        want = np.mean([x for x, l in zip(X, labels) if l == name], axis=0)
        assert np.allclose(once.centroid(name), want) and np.allclose(
            pieces.centroid(name), want
        )


def test_a_class_can_come_later():
    model = NearestCentroid()
    model.learn(np.array([[0.0, 0.0]]), ["old"])
    assert model.predict(np.array([[5.0, 5.0]])) == ["old"]
    model.learn(np.array([[6.0, 6.0]]), ["new"])
    assert model.predict(np.array([[5.0, 5.0], [1.0, 1.0]])) == ["new", "old"]


def test_at_the_same_distance_the_first_class_wins():
    model = NearestCentroid()
    model.learn(np.array([[2.0], [0.0]]), ["z", "a"])
    assert model.predict(np.array([[1.0]])) == ["z"]


def test_the_rows_are_not_kept():
    model = NearestCentroid()
    rng = np.random.default_rng(1)
    for _ in range(30):
        model.learn(rng.normal(size=(100, 4)), ["a", "b"] * 50)

    def numbers(thing):
        if isinstance(thing, np.ndarray):
            return thing.size
        if isinstance(thing, dict):
            return sum(numbers(v) for v in thing.values())
        return sum(numbers(v) for v in thing) if isinstance(thing, (list, tuple)) else 1

    assert sum(numbers(v) for v in vars(model).values()) < 100


def test_whole_numbers_have_means_too():
    model = NearestCentroid()
    X = np.array([[1, 2], [2, 2]])
    model.learn(X, ["a", "a"])
    assert model.centroid("a").tolist() == [1.5, 2]
    assert X.tolist() == [[1, 2], [2, 2]]


def test_nobody_changes_the_model_from_outside():
    model, X = NearestCentroid(), np.array([[1.0, 1.0], [3.0, 3.0]])
    model.learn(X[:1], ["a"])
    X[0] = 99
    model.centroid("a")[:] = 77
    model.learn(X[1:], ["a"])
    assert model.centroid("a").tolist() == [2, 2] and X.tolist() == [[99, 99], [3, 3]]


def test_a_class_in_two_heaps_is_lost():
    rng = np.random.default_rng(2)
    y = np.arange(200) % 2
    X = rng.normal(size=(200, 2))
    X[y == 1, 0] += np.where(np.arange(100) % 2, 6.0, -6.0)
    model = NearestCentroid()
    model.learn(X, y.tolist())
    assert abs(np.mean(np.array(model.predict(X)) == y) - 0.5) < 0.15
