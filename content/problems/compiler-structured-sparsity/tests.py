import tracemalloc

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
squeeze, product = mod.squeeze, mod.product


def spread(values, places, m):
    """The full matrix, with zeros where something went."""
    rows, groups, n = values.shape
    full = np.zeros((rows, groups * m), dtype=values.dtype)
    for r in range(rows):
        for g in range(groups):
            for k in range(n):
                full[r, g * m + places[r, g, k]] = values[r, g, k]
    return full


def by_hand(W, n, m):
    out = np.zeros_like(W)
    for r in range(W.shape[0]):
        for g in range(0, W.shape[1], m):
            keep = sorted(range(g, g + m), key=lambda c: (-abs(W[r, c]), c))[:n]
            out[r, keep] = W[r, keep]
    return out


def test_the_two_largest_of_four_stay_in_their_order():
    values, places = squeeze(np.array([[1.0, -9.0, 2.0, 7.0], [5.0, 4.0, 3.0, 2.0]]))
    assert values.tolist() == [[[-9, 7]], [[5, 4]]] and places.tolist() == [
        [[1, 3]],
        [[0, 1]],
    ]


def test_equal_weights_stay_from_the_front():
    values, places = squeeze(np.array([[2.0, -2.0, 2.0, 1.0, 0.0, 0.0, 0.0, 0.0]]))
    assert places.tolist() == [[[0, 1], [0, 1]]] and values.tolist() == [
        [[2, -2], [0, 0]]
    ]


def test_the_shapes_and_types_are_as_said():
    W = np.ones((3, 24), dtype=np.float32)
    values, places = squeeze(W, n=3, m=8)
    assert values.shape == places.shape == (3, 3, 3)
    assert values.dtype == np.float32 and places.dtype == np.uint8


def test_other_groups_than_two_of_four():
    rng = np.random.default_rng(0)
    for n, m in ((1, 4), (2, 4), (1, 2), (8, 16), (4, 4)):
        W = rng.normal(size=(5, 32))
        np.testing.assert_array_equal(spread(*squeeze(W, n, m), m), by_hand(W, n, m))


def test_the_product_is_that_of_the_squeezed_matrix():
    rng = np.random.default_rng(1)
    for n, m in ((2, 4), (3, 8), (1, 2)):
        W, x = rng.normal(size=(7, 24)), rng.normal(size=24)
        np.testing.assert_allclose(
            product(*squeeze(W, n, m), x, m), by_hand(W, n, m) @ x
        )


def test_the_matrix_that_was_passed_in_stays():
    W = np.array([[4.0, 3.0, 2.0, 1.0]])
    squeeze(W)
    assert W.tolist() == [[4, 3, 2, 1]]


def test_the_product_does_not_build_the_matrix_again():
    rng = np.random.default_rng(2)
    values, places = squeeze(rng.normal(size=(500, 2000)), n=1, m=8)
    x = rng.normal(size=2000)
    tracemalloc.start()
    product(values, places, x, m=8)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    assert peak < 5e6  # the full matrix has 8 MB
