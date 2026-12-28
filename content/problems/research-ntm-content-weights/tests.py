import math

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
address, read, write = _module.address, _module.read, _module.write

STAY, ON, BACK = (
    np.array([0.0, 1.0, 0.0]),
    np.array([0.0, 0.0, 1.0]),
    np.array([1.0, 0.0, 0.0]),
)


def test_by_content_the_direction_counts():
    # Similarities 1, 0 and -1: the length of a row plays no part.
    M = np.array([[2.0, 0.0], [0.0, 9.0], [-0.1, 0.0]])
    got = address(M, np.zeros(3), np.array([5.0, 0.0]), 2.0, 1.0, STAY, 1.0)
    e = np.array([math.exp(2), 1, math.exp(-2)])
    assert np.allclose(got, e / e.sum())


def test_a_closed_gate_keeps_the_last_place():
    M, w = np.random.default_rng(0).normal(size=(4, 3)), np.array([0.1, 0.2, 0.3, 0.4])
    assert np.allclose(address(M, w, np.ones(3), 5.0, 0.0, STAY, 1.0), w)
    # Halfway, with all rows alike: the mean of the last address and equal shares.
    assert np.allclose(
        address(np.ones((4, 3)), w, np.ones(3), 5.0, 0.5, STAY, 1.0), (w + 0.25) / 2
    )


def test_the_moves_go_around_the_end():
    M, w = np.ones((4, 2)), np.array([0.0, 0.0, 0.3, 0.7])
    assert np.allclose(address(M, w, np.ones(2), 1.0, 0.0, ON, 1.0), [0.7, 0, 0, 0.3])
    assert np.allclose(address(M, w, np.ones(2), 1.0, 0.0, BACK, 1.0), [0, 0.3, 0.7, 0])
    assert np.allclose(
        address(M, np.eye(4)[0], np.ones(2), 1.0, 0.0, np.array([0.1, 0.2, 0.7]), 1.0),
        [0.2, 0.7, 0, 0.1],
    )


def test_sharpening_favors_the_larger_weight():
    w = np.array([0.6, 0.3, 0.1])
    got = address(np.ones((3, 2)), w, np.ones(2), 1.0, 0.0, STAY, 2.0)
    assert np.allclose(got, np.array([0.36, 0.09, 0.01]) / 0.46)


def test_all_four_moves_in_their_order():
    rng = np.random.default_rng(1)
    M, w, key, shift = (
        rng.normal(size=(5, 3)),
        rng.dirichlet(np.ones(5)),
        rng.normal(size=3),
        np.array([0.2, 0.5, 0.3]),
    )
    k = [
        M[i] @ key / (np.linalg.norm(M[i]) * np.linalg.norm(key) + 1e-8)
        for i in range(5)
    ]
    c = np.exp(3 * np.array(k)) / np.exp(3 * np.array(k)).sum()
    g = 0.4 * c + 0.6 * w
    s = [0.2 * g[(i + 1) % 5] + 0.5 * g[i] + 0.3 * g[(i - 1) % 5] for i in range(5)]
    want = np.array([v**1.7 for v in s])
    got = address(M, w, key, 3.0, 0.4, shift, 1.7)
    assert (
        got.shape == (5,)
        and np.allclose(got, want / want.sum())
        and np.isclose(got.sum(), 1)
    )


def test_empty_rows_and_a_large_beta():
    M = np.array([[0.0, 0.0], [1.0, 1.0], [-1.0, 0.0]])
    with np.errstate(over="raise", invalid="raise", divide="raise"):
        assert np.allclose(
            address(M, np.zeros(3), np.array([1.0, 1.0]), 900.0, 1.0, STAY, 1.0),
            [0, 1, 0],
        )
        assert np.allclose(
            address(np.zeros((3, 2)), np.zeros(3), np.ones(2), 900.0, 1.0, STAY, 1.0),
            1 / 3,
        )


def test_reading_and_writing_by_hand():
    M = np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]])
    assert np.allclose(read(M, np.array([0.25, 0.75])), [3.25, 4.25, 5.25])
    got = write(
        M, np.array([0.5, 0.0]), np.array([1.0, 0.0, 0.5]), np.array([10.0, 10.0, 0.0])
    )
    assert np.allclose(got, [[5.5, 7, 2.25], [4, 5, 6]])


def test_a_long_list_survives_only_with_sharpening():
    rows = np.random.default_rng(2).choice([-1.0, 1.0], size=(40, 6))
    wrong = []
    for gamma in (1.0, 5.0):
        M, w = np.zeros((64, 6)), np.eye(64)[0]
        for row in rows:
            M = write(M, w, np.ones(6), row)
            w = address(M, w, row, 1.0, 0.0, np.array([0.0, 0.1, 0.9]), gamma)
        wrong.append(np.mean(np.sign(M[:40]) != rows))
    assert wrong[0] > 0.2 and wrong[1] == 0


def test_what_is_passed_in_stays():
    M, w, key, shift, ones = (
        np.ones((3, 2)),
        np.array([0.2, 0.3, 0.5]),
        np.ones(2),
        ON.copy(),
        np.ones(2),
    )
    address(M, w, key, 1.0, 0.5, shift, 2.0)
    write(M, w, ones, 5 * ones)
    read(M, w)
    assert (
        (M == 1).all()
        and w.tolist() == [0.2, 0.3, 0.5]
        and (key == 1).all()
        and shift.tolist() == [0, 0, 1]
    )
