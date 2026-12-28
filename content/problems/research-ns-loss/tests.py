import math
import warnings

import numpy as np

from _load import load_solution

ns_step = load_solution(__file__).ns_step


def loss_of(v, u, U_neg):
    sigma = lambda z: 1 / (1 + math.exp(-z))
    return -math.log(sigma(u @ v)) - sum(math.log(sigma(-n @ v)) for n in U_neg)


def some(D, k, seed=0):
    rng = np.random.default_rng(seed)
    return rng.normal(size=D), rng.normal(size=D), rng.normal(size=(k, D))


def test_vectors_at_right_angles_by_hand():
    # Both dot products are 0, so both are believed with 1/2.
    v, u, U_neg = np.array([1.0, 0.0]), np.array([0.0, 2.0]), np.array([[0.0, 4.0]])
    loss, new_v, new_u, new_neg = ns_step(v, u, U_neg, rate=0.1)
    assert np.isclose(loss, 2 * math.log(2)) and isinstance(loss, float)
    assert (
        np.allclose(new_v, [1, -0.1])
        and np.allclose(new_u, [0.05, 2])
        and np.allclose(new_neg, [[-0.05, 4]])
    )


def test_the_loss_agrees_with_the_formula():
    for k in (1, 3, 8):
        v, u, U_neg = some(5, k, seed=k)
        assert np.isclose(ns_step(v, u, U_neg, 0.1)[0], loss_of(v, u, U_neg)), k


def test_every_vector_moves_against_its_slope():
    v, u, U_neg = some(4, 4, seed=1)
    _, new_v, new_u, new_neg = ns_step(v, u, U_neg, rate=1.0)
    e = 1e-6 * np.eye(4)
    slope = lambda f: np.array([(f(h) - f(-h)) / 2e-6 for h in e])
    assert np.allclose(v - new_v, slope(lambda h: loss_of(v + h, u, U_neg)), atol=1e-7)
    assert np.allclose(u - new_u, slope(lambda h: loss_of(v, u + h, U_neg)), atol=1e-7)
    for n in range(4):
        only = np.eye(4)[n][:, None]
        assert np.allclose(
            U_neg[n] - new_neg[n],
            slope(lambda h: loss_of(v, u, U_neg + only * h)),
            atol=1e-7,
        )


def test_the_real_pair_comes_closer_and_the_others_go_away():
    v, u, U_neg = some(6, 3, seed=2)
    before, others = u @ v, U_neg @ v
    for _ in range(200):
        loss, v, u, U_neg = ns_step(v, u, U_neg, rate=0.1)
    assert (
        u @ v > max(before, 2)
        and (U_neg @ v < np.minimum(others, -1.5)).all()
        and loss < 0.4
    )


def test_dot_products_of_any_size():
    v = np.array([1000.0])
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        good, new_v, _, _ = ns_step(v, np.array([1.0]), np.array([[-1.0]]), 0.1)
        bad, _, new_u, _ = ns_step(v, np.array([-1.0]), np.array([[1.0]]), 0.001)
    assert (
        np.isclose(good, 0)
        and np.allclose(new_v, v)
        and np.isclose(bad, 2000)
        and np.allclose(new_u, [0])
    )


def test_the_shapes_stay_the_same():
    v, u, U_neg = some(7, 2)
    _, *new = ns_step(v, u, U_neg, 0.1)
    assert [a.shape for a in new] == [(7,), (7,), (2, 7)]


def test_the_vectors_passed_in_stay_as_they_were():
    v, u, U_neg = some(3, 2, seed=3)
    before = v.copy(), u.copy(), U_neg.copy()
    ns_step(v, u, U_neg, 0.5)
    assert all(np.array_equal(a, b) for a, b in zip((v, u, U_neg), before))
