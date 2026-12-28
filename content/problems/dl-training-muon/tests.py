import numpy as np
import pytest
from solution import muon_step, orthogonalize

rng = np.random.default_rng(0)


def with_values(values, m, n, seed=0):
    U, _, Vt = np.linalg.svd(
        np.random.default_rng(seed).normal(size=(m, n)), full_matrices=False
    )
    return U, Vt, U @ np.diag(values) @ Vt


def test_without_rounds_only_the_norm_is_divided_out():
    M = np.array([[3.0, 0.0], [0.0, 4.0]])
    np.testing.assert_allclose(orthogonalize(M, 0), M / 5)


def test_a_round_applies_the_polynomial_to_each_singular_value():
    U, Vt, M = with_values([0.8, 0.6], 2, 2)
    f = lambda s: 3.4445 * s - 4.775 * s**3 + 2.0315 * s**5
    np.testing.assert_allclose(orthogonalize(M, 1), U @ np.diag([f(0.8), f(0.6)]) @ Vt)


def test_five_rounds_bring_all_values_close_to_one():
    for m, n in ((5, 5), (4, 9), (9, 4)):
        _, _, M = with_values([1000.0, 300.0, 100.0, 40.0, 40.0][: min(m, n)], m, n)
        values = np.linalg.svd(orthogonalize(M), compute_uv=False)
        assert values.min() > 0.65 and values.max() < 1.25


def test_the_directions_stay():
    U, Vt, M = with_values([10.0, 5.0, 1.0], 6, 3)
    inner = U.T @ orthogonalize(M) @ Vt.T
    np.testing.assert_allclose(inner, np.diag(np.diag(inner)), atol=1e-9)
    assert (np.diag(inner) > 0).all()


def test_the_size_of_the_gradient_does_not_matter():
    M = rng.normal(size=(4, 6))
    np.testing.assert_allclose(orthogonalize(M * 1e6), orthogonalize(M))


def test_a_matrix_of_zeros_stays_zero():
    np.testing.assert_array_equal(orthogonalize(np.zeros((3, 2))), np.zeros((3, 2)))


def test_a_step_uses_the_buffer_and_not_the_gradient_alone():
    W, grad, buffer = rng.normal(size=(3, 3, 4))
    new_W, new_buffer = muon_step(W, grad, buffer, lr=0.1, momentum=0.9)
    np.testing.assert_allclose(new_buffer, 0.9 * buffer + grad)
    np.testing.assert_allclose(new_W, W - 0.1 * orthogonalize(0.9 * buffer + grad))


def test_steps_lead_down_a_lopsided_valley():
    # The loss is half the squared distance, seen through directions of very
    # different weight
    scale, target, W, buffer = (
        np.diag([1.0, 0.1, 0.01]),
        rng.normal(size=(3, 3)),
        np.zeros((3, 3)),
        np.zeros((3, 3)),
    )
    for t in range(300):
        W, buffer = muon_step(
            W, scale @ (W - target), buffer, lr=0.05 * (1 - t / 300), momentum=0.8
        )
    assert np.abs(W - target).max() < 0.1


def test_nothing_that_is_passed_in_changes():
    W, grad, buffer = rng.normal(size=(3, 2, 5))
    before = W.copy(), grad.copy(), buffer.copy()
    muon_step(W, grad, buffer)
    for now, then in zip((W, grad, buffer), before):
        np.testing.assert_array_equal(now, then)
