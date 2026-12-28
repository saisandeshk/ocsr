import numpy as np

from _load import load_solution

_module = load_solution(__file__)
forward, backward = _module.bce_loss_forward, _module.bce_loss_backward


def test_only_the_probability_of_what_is_true_counts():
    probs = np.array([0.9, 0.9, 0.2, 0.2])
    target = np.array([1.0, 0.0, 1.0, 0.0])
    want = -np.log([0.9, 0.1, 0.2, 0.8])
    assert np.allclose(forward(probs, target, "none"), want)


def test_an_undecided_network_pays_log_2():
    assert np.isclose(forward(np.full(5, 0.5), np.array([1, 0, 1, 1, 0])), np.log(2))


def test_the_sum_and_the_mean_over_all_elements():
    probs = np.array([[0.9, 0.2], [0.5, 0.4]])
    target = np.array([[1, 0], [0, 1]])
    each = -np.log([0.9, 0.8, 0.5, 0.4])
    assert np.isclose(forward(probs, target, "sum"), each.sum())
    assert np.isclose(forward(probs, target), each.mean())


def test_exactly_0_and_1_cost_at_most_100():
    probs, target = np.array([0.0, 1.0, 1.0, 0.0]), np.array([1.0, 0.0, 1.0, 0.0])
    with np.errstate(all="raise"):
        assert np.allclose(forward(probs, target, "none"), [100, 100, 0, 0])
        assert np.isclose(forward(probs, target), 50)


def test_a_small_probability_is_not_touched_by_the_limit():
    assert np.isclose(forward(np.array([1e-30]), np.array([1.0])), 30 * np.log(10))


def test_the_gradient_by_hand():
    # For yes it is -1/p, for no 1/(1-p).
    probs, target = np.array([0.5, 0.2, 0.5, 0.8]), np.array([1.0, 1.0, 0.0, 0.0])
    want = np.array([-2.0, -5.0, 2.0, 5.0])
    assert np.allclose(backward(probs, target, "sum"), want)
    assert np.allclose(backward(probs, target), want / 4)


def test_the_gradient_stays_finite_at_the_ends():
    probs, target = np.array([0.0, 1.0, 1.0, 0.0]), np.array([1.0, 0.0, 1.0, 0.0])
    with np.errstate(all="raise"):
        assert np.allclose(backward(probs, target, "sum"), [-1e12, 1e12, 0, 0])


def test_the_gradient_is_the_measured_slope():
    rng = np.random.default_rng(0)
    probs, target, h = (
        rng.uniform(0.1, 0.9, size=(3, 2)),
        rng.integers(0, 2, size=(3, 2)),
        1e-6,
    )
    weights = rng.normal(size=(3, 2))
    got = backward(probs, target, "none", grad_output=weights)
    for i in np.ndindex(probs.shape):
        step = np.zeros((3, 2))
        step[i] = h
        up, down = (
            forward(probs + step, target, "none"),
            forward(probs - step, target, "none"),
        )
        assert np.isclose(got[i], (weights * (up - down)).sum() / (2 * h), atol=1e-6)


def test_the_arrays_stay_as_they_were():
    probs, target = np.array([0.0, 0.3]), np.array([1.0, 0.0])
    forward(probs, target)
    backward(probs, target)
    assert np.array_equal(probs, [0.0, 0.3])
    assert np.array_equal(target, [1.0, 0.0])
