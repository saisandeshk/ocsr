import numpy as np

from _load import load_solution

round_in_order = load_solution(__file__).round_in_order


def some(D, seed=0):
    """Weights, and the table H of inputs that come from four causes."""
    rng = np.random.default_rng(seed)
    X = rng.normal(size=(600, 4)) @ rng.normal(size=(4, D)) + 0.5 * rng.normal(
        size=(600, D)
    )
    return rng.normal(size=D), X.T @ X / 600


def error(v, w, H):
    return (v - w) @ H @ (v - w)


def test_inputs_that_have_nothing_in_common_are_plainly_rounded():
    w = np.array([0.3, -1.4, 0.9, 2.2])
    assert np.allclose(
        round_in_order(w, np.diag([1.0, 5.0, 2.0, 0.1]), 0.5), [0.5, -1.5, 1.0, 2.0]
    )


def test_two_weights_by_hand():
    # w0 = 0.4 goes to 0, so e = -0.4.
    # With H = [[1, 0.5], [0.5, 1]], G10 / G00 = -0.5, and w1 becomes 0.6.
    H = np.array([[1.0, 0.5], [0.5, 1.0]])
    assert np.allclose(round_in_order(np.array([0.4, 0.4]), H, 1.0), [0, 1])


def test_the_last_weight_takes_what_is_left():
    # The two inputs are almost the same, so only the sum of the weights counts:
    # 0.4 + 0.4 + 0.4 is close to 1.
    x = np.random.default_rng(1).normal(size=(300, 1))
    X = x + 0.01 * np.random.default_rng(2).normal(size=(300, 3))
    got = round_in_order(np.full(3, 0.4), X.T @ X / 300, 1.0)
    assert np.isclose(got.sum(), 1)


def test_every_result_is_a_multiple_of_the_scale():
    for D, scale in ((1, 0.1), (6, 0.25), (15, 1.5)):
        w, H = some(D, seed=D)
        got = round_in_order(w, H, scale) / scale
        assert got.shape == (D,) and np.allclose(got, np.rint(got), atol=1e-9)


def test_the_output_is_disturbed_less_than_by_plain_rounding():
    plain, smart = [], []
    for seed in range(20):
        w, H = some(32, seed=seed)
        plain.append(error(0.5 * np.rint(w / 0.5), w, H))
        smart.append(error(round_in_order(w, H, 0.5), w, H))
    assert (
        np.mean(smart) < 0.35 * np.mean(plain) and np.mean(np.less(smart, plain)) >= 0.9
    )


def test_each_step_is_the_best_answer_of_the_rest():
    # After the first weight is fixed, the others solve a least squares problem.
    # Only the first step is looked at here.
    w, H = some(5, seed=3)
    e = np.rint(w[0]) - w[0]
    rest = w[1:] - np.linalg.solve(H[1:, 1:], H[1:, 0] * e)
    want = [np.rint(w[0]), np.rint(rest[0])]
    assert np.allclose(round_in_order(w, H, 1.0)[:2], want)


def test_a_fine_scale_changes_almost_nothing():
    w, H = some(8, seed=4)
    assert np.allclose(round_in_order(w, H, 1e-6), w, atol=2e-5)


def test_nothing_that_was_passed_in_is_changed():
    w, H = some(4)
    before = w.copy(), H.copy()
    round_in_order(w, H, 0.5)
    assert np.array_equal(w, before[0]) and np.array_equal(H, before[1])
