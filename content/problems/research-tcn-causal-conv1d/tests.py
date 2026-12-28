import numpy as np

from _load import load_solution

mod = load_solution(__file__)
causal_conv, reach = mod.causal_conv, mod.reach


def test_a_single_weight_scales_the_signal():
    assert np.allclose(
        causal_conv(np.array([[1.0, 2.0, 3.0]]), np.array([2.0])), [[2, 4, 6]]
    )


def test_the_second_weight_belongs_to_the_past():
    assert np.allclose(
        causal_conv(np.array([[1.0, 2.0, 5.0]]), np.array([0.0, 1.0])), [[0, 1, 2]]
    )


def test_two_weights_by_hand():
    assert np.allclose(
        causal_conv(np.array([[1.0, 2.0, 5.0]]), np.array([3.0, -1.0])), [[3, 5, 13]]
    )


def test_the_dilation_skips_values():
    x = np.array([[1.0, 2.0, 3.0, 4.0, 5.0, 6.0]])
    assert np.allclose(
        causal_conv(x, np.array([1.0, 10.0]), dilation=3), [[1, 2, 3, 14, 25, 36]]
    )


def test_it_agrees_with_the_formula():
    rng = np.random.default_rng(0)
    x, w = rng.normal(size=(3, 17)), rng.normal(size=4)
    for d in (1, 2, 5):
        want = [
            [
                sum(w[j] * row[t - d * j] for j in range(4) if t >= d * j)
                for t in range(17)
            ]
            for row in x
        ]
        assert np.allclose(causal_conv(x, w, d), want)


def test_a_change_is_never_felt_before_it_comes():
    rng = np.random.default_rng(1)
    x, w = rng.normal(size=(2, 30)), rng.normal(size=3)
    y = x.copy()
    y[0, 12] += 5
    moved = ~np.isclose(
        causal_conv(causal_conv(x, w, 1), w, 4), causal_conv(causal_conv(y, w, 1), w, 4)
    )
    assert not moved[0, :12].any() and moved[0, 12] and not moved[1].any()


def test_a_kernel_longer_than_the_signal():
    x = np.array([[1.0, 2.0]])
    assert np.allclose(causal_conv(x, np.ones(9), dilation=4), x)
    assert np.allclose(causal_conv(x, np.ones(9)), [[1, 3]])


def test_the_reach_of_a_stack():
    assert (
        reach(3, [1]) == 3
        and reach(2, [1, 2, 4, 8]) == 16
        and reach(3, [1, 1, 1]) == 7
        and reach(5, []) == 1
    )


def test_the_reach_is_what_an_impulse_shows():
    x = np.zeros((1, 60))
    x[0, 5] = 1
    for d in (1, 3, 9):
        x = causal_conv(x, np.ones(3), d)
    felt = np.flatnonzero(x[0])
    assert felt[0] == 5 and felt[-1] - felt[0] + 1 == reach(3, [1, 3, 9])


def test_the_signal_is_not_changed():
    x = np.ones((1, 4))
    causal_conv(x, np.array([2.0, 1.0]))
    assert np.array_equal(x, np.ones((1, 4)))
