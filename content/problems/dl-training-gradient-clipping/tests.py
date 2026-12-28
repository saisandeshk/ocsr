import numpy as np

from _load import load_solution

_module = load_solution(__file__)
compute_global_norm, clip_grad_norm = (
    _module.compute_global_norm,
    _module.clip_grad_norm,
)


def test_the_length_of_one_vector():
    assert np.isclose(compute_global_norm([np.array([3.0, -4.0])]), 5.0)


def test_the_length_of_several_arrays_is_not_the_sum_of_theirs():
    assert np.isclose(compute_global_norm([np.array([3.0]), np.array([[4.0]])]), 5.0)
    grads = [np.ones((2, 3)), np.ones(10), np.array(0.0)]
    assert np.isclose(compute_global_norm(grads), 4.0)


def test_what_is_too_long_gets_exactly_as_long_as_allowed():
    rng = np.random.default_rng(0)
    clipped = clip_grad_norm([rng.normal(size=(5, 4)) * 10, rng.normal(size=7)], 2.0)
    assert np.isclose(compute_global_norm(clipped), 2.0, atol=1e-5)


def test_all_arrays_are_shortened_by_one_factor():
    # The first is short, the second long. Together they are 13 long.
    a, b = clip_grad_norm([np.array([3.0, 4.0]), np.array([[12.0]])], 1.3)
    assert np.allclose(a, [0.3, 0.4], atol=1e-5)
    assert np.allclose(b, [[1.2]], atol=1e-5)


def test_what_is_short_enough_stays():
    a, b = clip_grad_norm([np.array([3.0, 4.0]), np.array([[12.0]])], 100.0)
    assert np.array_equal(a, [3, 4])
    assert np.array_equal(b, [[12]])


def test_the_direction_stays():
    rng = np.random.default_rng(1)
    grads = [rng.normal(size=(3, 3)) * 100, rng.normal(size=4) * 0.01]
    before = np.concatenate([g.ravel() for g in grads])
    after = np.concatenate([g.ravel() for g in clip_grad_norm(grads, 1.0)])
    assert np.isclose(before @ after, np.linalg.norm(before) * np.linalg.norm(after))


def test_no_gradient_at_all():
    with np.errstate(all="raise"):
        (g,) = clip_grad_norm([np.zeros(3)], 1.0)
    assert np.array_equal(g, np.zeros(3))


def test_the_gradients_that_were_passed_in_stay():
    grads = [np.array([30.0, 40.0]), np.array([1.0])]
    short = clip_grad_norm(grads, 100.0)
    clip_grad_norm(grads, 1.0)
    assert np.array_equal(grads[0], [30, 40])
    short[0][0] = -1.0
    assert grads[0][0] == 30.0
