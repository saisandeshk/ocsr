import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
lvq1_step, lvq1_train, classify = mod.lvq1_step, mod.lvq1_train, mod.classify
P = np.array([[0.0, 0.0], [10.0, 0.0]])
NAMES = np.array([5, 8])


def test_a_friend_comes_closer():
    moved, winner = lvq1_step(P, NAMES, np.array([2.0, 4.0]), 5, 0.25)
    assert moved.tolist() == [[0.5, 1], [10, 0]] and winner == 0 and type(winner) is int


def test_a_stranger_is_avoided():
    moved, winner = lvq1_step(P, NAMES, np.array([8.0, 4.0]), 5, 0.5)
    assert moved.tolist() == [[0, 0], [11, -2]] and winner == 1


def test_only_the_nearest_moves_even_if_another_has_the_right_label():
    moved, winner = lvq1_step(P, NAMES, np.array([1.0, 0.0]), 8, 0.1)
    assert winner == 0 and np.allclose(moved, [[-0.1, 0], [10, 0]])


def test_at_the_same_distance_the_first_one_moves():
    assert lvq1_step(P, NAMES, np.array([5.0, 0.0]), 8, 0.1)[1] == 0


def test_the_steps_shrink_from_round_to_round():
    # Shares of 0.4 and 0.2. The row at 10 pulls: 0 -> 4 -> 5.2.
    got = lvq1_train(
        np.array([[0.0]]), np.array([1]), np.array([[10.0]]), np.array([1]), 0.4, 2
    )
    assert np.allclose(got, [[5.2]])


def test_training_is_one_step_after_the_other():
    rng = np.random.default_rng(0)
    X, y = rng.normal(size=(12, 3)), rng.integers(0, 2, size=12)
    start, names = rng.normal(size=(4, 3)), np.array([0, 1, 1, 0])
    want = start.tolist()
    for r in range(3):
        for x, label in zip(X, y):
            d = [sum((a - b) ** 2 for a, b in zip(p, x)) for p in want]
            i = d.index(min(d))
            step = 0.3 * (1 - r / 3) * (1 if names[i] == label else -1)
            want[i] = [a + step * (b - a) for a, b in zip(want[i], x)]
    assert np.allclose(lvq1_train(start, names, X, y, 0.3, 3), want)


def test_no_rounds_change_nothing_and_give_a_copy():
    got = lvq1_train(P, NAMES, P, NAMES, 0.5, 0)
    got[0] = 99
    assert P.tolist() == [[0, 0], [10, 0]]


def test_the_nearest_prototype_gives_the_label():
    assert classify(
        P, NAMES, np.array([[4.0, 0.0], [6.0, 9.0], [5.0, 1.0]])
    ).tolist() == [5, 8, 5]


def test_two_prototypes_find_the_two_heaps_of_their_class():
    rng = np.random.default_rng(1)
    y = np.arange(200) % 2
    X = rng.normal(size=(200, 2))
    X[y == 1, 1] += np.where(np.arange(100) % 2, 7.0, -7.0)
    start, names = np.array([[2.0, 0.0], [3.0, 1.0], [3.0, -1.0]]), np.array([0, 1, 1])
    found = lvq1_train(start, names, X, y, 0.1, 15)
    assert (classify(found, names, X) == y).mean() > 0.98
    assert np.allclose(np.sort(found[1:, 1]), [-7, 7], atol=1) and start.tolist() == [
        [2, 0],
        [3, 1],
        [3, -1],
    ]
