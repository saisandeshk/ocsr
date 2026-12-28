import math
import warnings

import numpy as np

from _load import load_solution

info_nce = load_solution(__file__).info_nce


def some(N, D, seed=0):
    return np.random.default_rng(seed).normal(size=(2, N, D))


def loss_of(scores):
    """The loss by its formula, row by row."""
    return np.mean(
        [
            -math.log(math.exp(s[i]) / sum(math.exp(v) for v in s))
            for i, s in enumerate(scores)
        ]
    )


def scores_of(images, texts, temperature):
    cos = lambda a, b: a @ b / math.sqrt((a @ a) * (b @ b))
    return np.array([[cos(a, b) / temperature for b in texts] for a in images])


def test_two_pairs_by_hand():
    # The scores are 1 and 0, then 0 and 1.
    loss, push = info_nce(np.eye(2), np.eye(2), temperature=1.0)
    p = math.e / (math.e + 1)
    assert np.isclose(loss, -math.log(p)) and isinstance(loss, float)
    assert np.allclose(push, np.array([[p - 1, 1 - p], [1 - p, p - 1]]) / 2)


def test_agrees_with_the_formula():
    for N, D in ((4, 4), (5, 3), (3, 7)):
        a, b = some(N, D, seed=N)
        assert np.isclose(info_nce(a, b, 0.3)[0], loss_of(scores_of(a, b, 0.3))), (N, D)


def test_pictures_choose_among_captions_and_not_the_other_way():
    a, b = some(4, 3, seed=1)
    assert not np.isclose(info_nce(a, b, 0.3)[0], info_nce(b, a, 0.3)[0])


def test_the_pushes_are_the_slopes_of_the_loss():
    a, b = some(4, 5, seed=2)
    s = scores_of(a, b, 0.5)
    push = info_nce(a, b, 0.5)[1]
    for i in range(4):
        for j in range(4):
            h = np.zeros((4, 4))
            h[i, j] = 1e-5
            assert np.isclose(
                push[i, j], (loss_of(s + h) - loss_of(s - h)) / 2e-5, atol=1e-8
            ), (i, j)


def test_vectors_that_know_nothing_pay_the_logarithm_of_the_number():
    loss, push = info_nce(np.ones((8, 3)), np.ones((8, 3)))
    assert np.isclose(loss, math.log(8)) and np.allclose(push, (1 / 8 - np.eye(8)) / 8)


def test_the_lengths_play_no_part():
    a, b = some(4, 3, seed=3)
    longer = a * np.array([[1.0], [20.0], [0.1], [3.0]])
    assert np.isclose(info_nce(a, b)[0], info_nce(longer, 7 * b)[0])


def test_tiny_temperatures_do_not_overflow():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        loss, push = info_nce(np.eye(3), np.eye(3), temperature=0.001)
        wrong, _ = info_nce(np.eye(3), np.roll(np.eye(3), 1, axis=0), temperature=0.001)
    assert np.isclose(loss, 0) and np.allclose(push, 0) and np.isclose(wrong, 1000)


def test_nothing_is_changed():
    a, b = np.array([[3.0, 4.0], [1.0, 0.0]]), np.array([[0.0, 2.0], [2.0, 2.0]])
    info_nce(a, b)
    assert a.tolist() == [[3, 4], [1, 0]] and b.tolist() == [[0, 2], [2, 2]]
