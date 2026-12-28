import numpy as np

from _load import load_solution

_module = load_solution(__file__)
conv1d, find = _module.conv1d, _module.find


def loops(x, w, stride):
    (C, T), (F, _, K) = x.shape, w.shape
    starts = range(0, T - K + 1, stride)
    return [
        [
            sum(w[f, c, k] * x[c, s + k] for c in range(C) for k in range(K))
            for s in starts
        ]
        for f in range(F)
    ]


def test_differences_of_neighbors():
    got = conv1d(np.array([[1.0, 2.0, 4.0, 7.0, 7.0]]), np.array([[[-1.0, 1.0]]]))
    assert np.allclose(got, [[1, 2, 3, 0]])


def test_the_filter_is_not_turned_around():
    got = conv1d(np.array([[0.0, 0.0, 1.0, 0.0, 0.0]]), np.array([[[1.0, 2.0, 3.0]]]))
    assert np.allclose(got, [[3, 2, 1]])


def test_channels_and_filters_agree_with_loops():
    rng = np.random.default_rng(0)
    for C, T, F, K, stride in (
        (1, 9, 1, 3, 1),
        (3, 10, 2, 4, 1),
        (2, 11, 5, 3, 2),
        (4, 12, 3, 5, 3),
        (2, 6, 1, 6, 4),
    ):
        x, w = rng.normal(size=(C, T)), rng.normal(size=(F, C, K))
        got = conv1d(x, w, stride)
        assert got.shape == (F, (T - K) // stride + 1) and np.allclose(
            got, loops(x, w, stride)
        )


def test_the_channels_are_added_up():
    x = np.array([[1.0, 2.0, 3.0], [10.0, 20.0, 30.0]])
    assert np.allclose(conv1d(x, np.array([[[1.0], [1.0]]])), [[11, 22, 33]])


def test_a_filter_that_does_not_fit_gives_nothing():
    assert conv1d(np.ones((2, 3)), np.ones((4, 2, 5))).shape == (4, 0)
    assert conv1d(np.ones((1, 3)), np.ones((1, 1, 3)), stride=2).tolist() == [[3.0]]


def test_a_shape_is_found_without_noise():
    shape = np.array([1.0, 5.0, 2.0, -3.0])
    x = np.zeros((2, 40))
    x[:, 17:21] = shape
    got = find(x, shape)
    assert got == 17 and type(got) is int


def test_a_high_signal_is_no_match():
    # A plateau of 100 is much louder than the shape.
    # A filter whose weights add up to 0 does not hear it.
    shape = np.array([4.0, 6.0, 4.0, 2.0])
    x = np.full((1, 60), 100.0)
    x[0, 30:34] += 3 * (shape - shape.mean())
    assert find(x, shape) == 30


def test_eight_sensors_hear_what_one_does_not():
    shape = np.sin(np.arange(60) / 3) * np.hanning(60)
    share = []
    for sensors in (1, 8):
        hits = 0
        for i in range(40):
            rng = np.random.default_rng(i)
            x, at = 1.5 * rng.normal(size=(sensors, 800)), int(rng.integers(740))
            x[:, at : at + 60] += shape
            hits += abs(find(x, shape) - at) <= 1
        share.append(hits / 40)
    assert share[0] < 0.6 and share[1] > 0.9


def test_what_is_passed_in_stays():
    x, w, shape = np.ones((2, 6)), np.ones((1, 2, 3)), np.array([1.0, 2.0, 4.0])
    conv1d(x, w)
    find(x, shape)
    assert (x == 1).all() and (w == 1).all() and shape.tolist() == [1, 2, 4]
