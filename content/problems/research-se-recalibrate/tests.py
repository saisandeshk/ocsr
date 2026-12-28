import numpy as np

from _load import load_solution

mod = load_solution(__file__)
squeeze, excite, recalibrate = mod.squeeze, mod.excite, mod.recalibrate


def test_the_mean_of_each_map():
    x = np.array(
        [[[1.0, 3.0], [5.0, 7.0]], [[-1.0, 0.0], [0.0, 1.0]], [[2.0, 2.0], [2.0, 2.0]]]
    )
    assert np.allclose(squeeze(x), [4, 0, 2])


def test_the_volumes_by_hand():
    s, W1, W2 = (
        np.array([1.0, 2.0]),
        np.array([[1.0, 1.0], [1.0, -1.0]]),
        np.array([[1.0, 5.0], [-1.0, 5.0]]),
    )
    # Inside: (3, -1), and after the ReLU (3, 0).
    assert np.allclose(excite(s, W1, W2), [1 / (1 + np.exp(-3)), 1 / (1 + np.exp(3))])


def test_without_weights_every_map_has_half_its_volume():
    x = np.random.default_rng(0).normal(size=(4, 3, 5))
    assert np.allclose(recalibrate(x, np.zeros((2, 4)), np.zeros((4, 2))), x / 2)


def test_all_places_of_a_map_have_the_same_volume():
    rng = np.random.default_rng(1)
    x, W1, W2 = (
        rng.normal(size=(6, 4, 7)),
        rng.normal(size=(2, 6)),
        rng.normal(size=(6, 2)),
    )
    g = excite(squeeze(x), W1, W2)
    ratio = recalibrate(x, W1, W2) / x
    assert g.shape == (6,) and np.all((0 < g) & (g < 1))
    for c in range(6):
        assert np.allclose(ratio[c], g[c])


def test_one_map_can_silence_another():
    W1, W2 = np.array([[1.0, 0.0]]), np.array([[0.0], [-20.0]])
    x = np.stack([np.full((2, 2), 3.0), np.ones((2, 2))])
    assert np.allclose(recalibrate(x, W1, W2)[1], 0) and np.allclose(
        recalibrate(x * [[[0]], [[1]]], W1, W2)[1], 0.5
    )


def test_several_maps_can_be_loud_at_once():
    g = excite(np.ones(3), np.ones((1, 3)), np.full((3, 1), 4.0))
    assert np.all(g > 0.99)


def test_large_numbers_do_no_harm():
    with np.errstate(over="raise", invalid="raise"):
        g = excite(
            np.array([1000.0, 0.0]), np.array([[1.0, 0.0]]), np.array([[1.0], [-1.0]])
        )
    assert np.allclose(g, [1, 0])


def test_the_maps_stay_as_they_were():
    x = np.ones((2, 3, 3))
    recalibrate(x, np.ones((1, 2)), np.ones((2, 1)))
    assert np.all(x == 1)
