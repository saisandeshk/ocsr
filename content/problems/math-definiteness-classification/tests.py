import numpy as np

from _load import load_solution

_module = load_solution(__file__)
kind_of_point = _module.kind_of_point
way_down = _module.way_down


def with_curvatures(values, seed=0):
    n = len(values)
    Q = np.linalg.qr(np.random.default_rng(seed).normal(size=(n, n)))[0]
    H = Q @ np.diag(values) @ Q.T
    return (H + H.T) / 2, Q


def test_the_three_clear_cases():
    assert kind_of_point(np.diag([1.0, 5.0])) == "valley"
    assert kind_of_point(np.diag([-1.0, -5.0])) == "peak"
    assert kind_of_point(np.diag([1.0, -5.0])) == "saddle"


def test_a_flat_direction_leaves_it_open():
    for values in ([0.0, 3.0], [0.0, -3.0], [0.0, 0.0], [1e-12, 1.0]):
        assert kind_of_point(np.diag(values)) == "unclear", values


def test_a_flat_direction_does_not_hide_a_saddle():
    assert kind_of_point(np.diag([1.0, 0.0, -1.0])) == "saddle"


def test_the_diagonal_is_not_enough():
    H = np.array([[1.0, 3.0], [3.0, 1.0]])
    assert kind_of_point(H) == "saddle"
    assert np.allclose(np.abs(way_down(H)), 0.5**0.5) and np.prod(way_down(H)) < 0


def test_turned_surfaces_in_many_dimensions():
    for values, word in (
        ([1, 2, 3, 4], "valley"),
        ([-1, -2, -3, -4], "peak"),
        ([-1, -2, 3, 4], "saddle"),
    ):
        assert (
            kind_of_point(with_curvatures(np.array(values, float), seed=1)[0]) == word
        )


def test_the_tolerance_can_be_chosen():
    H = np.diag([0.01, 2.0])
    assert kind_of_point(H) == "valley" and kind_of_point(H, tolerance=0.1) == "unclear"
    assert way_down(np.diag([-0.01, 2.0]), tolerance=0.1) is None


def test_a_curvature_of_exactly_the_tolerance_counts_as_flat():
    for values in ([1.0, 2.0], [-1.0, -2.0], [-1.0, 2.0], [-2.0, 1.0]):
        assert kind_of_point(np.diag(values), tolerance=1.0) == "unclear", values
    assert way_down(np.diag([-1.0, 2.0]), tolerance=1.0) is None


def test_the_steepest_way_down():
    H, Q = with_curvatures([0.5, -4.0, -1.0, 2.0], seed=2)
    got, want = way_down(H), Q[:, 1]
    assert (
        got.shape == (4,)
        and np.isclose(np.linalg.norm(got), 1)
        and np.isclose(abs(got @ want), 1)
    )
    assert got[np.abs(got).argmax()] > 0
    assert np.allclose(way_down(np.diag([1.0, 2.0, -3.0])), [0, 0, 1])


def test_no_way_down_from_a_valley():
    assert (
        way_down(np.diag([1.0, 5.0])) is None and way_down(np.diag([0.0, 5.0])) is None
    )


def test_the_matrix_stays_as_it_was():
    H = np.array([[1.0, 3.0], [3.0, 1.0]])
    kind_of_point(H)
    way_down(H)
    assert H.tolist() == [[1, 3], [3, 1]]
