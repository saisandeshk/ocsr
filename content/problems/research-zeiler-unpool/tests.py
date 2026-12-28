import numpy as np

from _load import load_solution

mod = load_solution(__file__)
max_pool, unpool = mod.max_pool, mod.unpool


def test_the_largest_values_and_their_places():
    x = np.array([[1.0, 5, 2, 0, 0, 3], [3, 4, 9, 1, 8, 1]])
    pooled, switches = max_pool(x, 2)
    assert np.array_equal(pooled, [[5, 9, 8]]) and np.array_equal(switches, [[1, 2, 2]])
    assert switches.dtype.kind == "i"


def test_the_first_of_equal_values_counts():
    _, switches = max_pool(np.zeros((6, 3)), 3)
    assert np.array_equal(switches, [[0], [0]])


def test_negative_values_can_be_the_largest():
    pooled, switches = max_pool(np.array([[-4.0, -2.0], [-1.0, -3.0]]), 2)
    assert pooled[0, 0] == -1 and switches[0, 0] == 2


def test_each_window_agrees_with_a_search():
    x = np.random.default_rng(0).normal(size=(9, 12))
    pooled, switches = max_pool(x, 3)
    assert pooled.shape == switches.shape == (3, 4)
    for i in range(3):
        for j in range(4):
            window = x[3 * i : 3 * i + 3, 3 * j : 3 * j + 3]
            assert (
                pooled[i, j]
                == window.max()
                == window[switches[i, j] // 3, switches[i, j] % 3]
            )


def test_the_values_go_back_to_their_places():
    x = np.random.default_rng(1).normal(size=(8, 6))
    back = unpool(*max_pool(x, 2), 2)
    assert back.shape == x.shape and np.count_nonzero(back) == 12
    assert np.all((back == x) | (back == 0))
    assert np.array_equal(
        max_pool(np.abs(x), 2)[0], max_pool(unpool(*max_pool(np.abs(x), 2), 2), 2)[0]
    )


def test_other_values_can_be_put_there():
    got = unpool(np.array([[1.5, -2.0]]), np.array([[3, 4]]), 3)
    want = np.zeros((3, 6))
    want[1, 0], want[1, 4] = 1.5, -2
    assert np.array_equal(got, want)


def test_it_is_the_gradient_of_max_pooling():
    rng = np.random.default_rng(2)
    x, g = rng.normal(size=(4, 4)), rng.normal(size=(2, 2))
    back = unpool(g, max_pool(x, 2)[1], 2)
    for i, j in np.ndindex(4, 4):
        step = np.zeros((4, 4))
        step[i, j] = 1e-6
        change = (
            (max_pool(x + step, 2)[0] - max_pool(x - step, 2)[0]) * g
        ).sum() / 2e-6
        assert np.isclose(back[i, j], change, atol=1e-6)


def test_the_map_stays_as_it_was():
    x = np.arange(16.0).reshape(4, 4)
    pooled, switches = max_pool(x, 2)
    unpool(pooled, switches, 2)
    assert np.array_equal(x, np.arange(16.0).reshape(4, 4))
