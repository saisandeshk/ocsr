import numpy as np

from _load import load_solution

silhouette_score = load_solution(__file__).silhouette_score

PAIRS = np.array([[0.0], [1.0], [10.0], [11.0]])


def slow(X, labels):
    """The definition, point by point."""
    total = 0
    for i in range(len(X)):
        far = {}
        for j in range(len(X)):
            if i != j:
                far.setdefault(labels[j], []).append(np.linalg.norm(X[i] - X[j]))
        own = far.pop(labels[i], None)
        if own:
            a, b = np.mean(own), min(map(np.mean, far.values()))
            total += (b - a) / max(a, b)
    return total / len(X)


def test_two_pairs_by_hand():
    # For the outer points a is 1 and b 10.5, for the inner ones b is 9.5.
    want = (9.5 / 10.5 + 8.5 / 9.5) / 2
    assert np.isclose(silhouette_score(PAIRS, np.array([0, 0, 1, 1])), want)


def test_a_wrong_grouping_is_negative():
    assert silhouette_score(PAIRS, np.array([0, 1, 0, 1])) < -0.3


def test_a_point_between_two_groups():
    X = np.array([[-1.0], [0.0], [1.0], [1.0]])
    # The point at 0 is 1 away from its partner and 1 from the others.
    assert np.isclose(
        silhouette_score(X, np.array([0, 0, 1, 1])), (0.5 + 0 + 1 + 1) / 4
    )


def test_a_point_alone_in_its_group_counts_as_0():
    X = np.array([[0.0], [1.0], [50.0]])
    want = (49 / 50 + 48 / 49 + 0) / 3
    assert np.isclose(silhouette_score(X, np.array([3, 3, 8])), want)


def test_a_single_group_has_nothing_to_compare_with():
    assert silhouette_score(PAIRS, np.array([5, 5, 5, 5])) == 0.0


def test_the_nearest_of_the_other_groups_counts():
    X = np.array([[0.0], [2.0], [6.0], [6.0], [100.0], [100.0]])
    labels = np.array([0, 0, 1, 1, 2, 2])
    assert np.isclose(silhouette_score(X, labels), slow(X, labels))


def test_the_names_of_the_groups_do_not_matter():
    a, b = np.array([0, 0, 1, 1]), np.array([7, 7, -3, -3])
    assert np.isclose(silhouette_score(PAIRS, a), silhouette_score(PAIRS, b))


def test_points_that_all_lie_in_one_place():
    with np.errstate(all="raise"):
        assert silhouette_score(np.zeros((4, 2)), np.array([0, 0, 1, 1])) == 0.0


def test_it_agrees_with_the_definition():
    rng = np.random.default_rng(0)
    for _ in range(10):
        X, labels = rng.normal(size=(18, 3)), rng.integers(0, 4, size=18)
        assert np.isclose(silhouette_score(X, labels), slow(X, labels))


def test_the_result_is_a_float():
    assert type(silhouette_score(PAIRS, np.array([0, 0, 1, 1]))) is float
