import numpy as np

from _load import load_solution

_module = load_solution(__file__)
kinds_of_points = _module.kinds_of_points


def _by_hand(X, eps, min_points):
    def near(i):
        return [
            j
            for j in range(len(X))
            if sum((a - b) ** 2 for a, b in zip(X[i], X[j])) ** 0.5 <= eps
        ]

    core = [len(near(i)) >= min_points for i in range(len(X))]
    return [
        "core" if core[i] else "border" if any(core[j] for j in near(i)) else "noise"
        for i in range(len(X))
    ]


def test_a_crowd_and_a_loner():
    X = np.array([[0.0, 0], [0, 1], [1, 0], [9, 9]])
    assert kinds_of_points(X, 1.5, 3) == ["core", "core", "core", "noise"]


def test_the_point_itself_counts():
    X = np.array([[0.0], [0.5], [9.0]])
    assert kinds_of_points(X, 1.0, 2) == ["core", "core", "noise"]
    assert kinds_of_points(X, 1.0, 1) == ["core", "core", "core"]


def test_a_border_point_is_near_a_core_point():
    X = np.array([[0.0], [1.0], [2.0], [3.0]])
    assert kinds_of_points(X, 1.0, 3) == ["border", "core", "core", "border"]


def test_near_a_border_point_is_not_enough():
    # Only the point 2 has three neighbors besides itself.
    # The point 4 sees the border point 3 alone.
    X = np.array([[1.0], [1.5], [2.0], [3.0], [4.0]])
    assert kinds_of_points(X, 1.0, 4) == ["border", "border", "core", "border", "noise"]


def test_the_edge_is_within_reach():
    X = np.array([[0.0, 0.0], [3.0, 4.0]])
    assert kinds_of_points(X, 5.0, 2) == ["core", "core"]
    assert kinds_of_points(X, 4.999, 2) == ["noise", "noise"]


def test_random_points_against_the_definition():
    rng = np.random.default_rng(0)
    for eps, min_points in ((0.4, 4), (0.8, 6), (0.6, 3)):
        X = rng.normal(size=(60, 2))
        got = kinds_of_points(X, eps, min_points)
        assert got == _by_hand(X, eps, min_points)
        assert set(got) == {"core", "border", "noise"}


def test_nobody_is_in_a_crowd():
    X = np.arange(5.0)[:, None] * 10
    assert kinds_of_points(X, 1.0, 2) == ["noise"] * 5


def test_plain_words_in_a_list():
    got = kinds_of_points(np.zeros((2, 3)), 1.0, 2)
    assert type(got) is list and all(type(word) is str for word in got)
