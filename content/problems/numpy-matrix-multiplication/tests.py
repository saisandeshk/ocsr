import tracemalloc

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
costs = _module.costs
product_of_three = _module.product_of_three


class Noted(np.ndarray):
    """An array that writes down the shapes of each product that it takes part in."""

    seen = []

    def __array_ufunc__(self, ufunc, method, *inputs, **kw):
        if ufunc is np.matmul:
            Noted.seen.append(tuple(np.shape(x) for x in inputs))
        out = getattr(ufunc, method)(*(np.asarray(x) for x in inputs), **kw)
        return np.asarray(out).view(Noted)


def some(M, K, L, N, seed=0):
    rng = np.random.default_rng(seed)
    return [rng.normal(size=s) for s in ((M, K), (K, L), (L, N))]


def test_both_ways_counted_by_hand():
    # (2, 3) (3, 4) is 24, (2, 4) (4, 5) is 40.
    # (3, 4) (4, 5) is 60, (2, 3) (3, 5) is 30.
    assert costs(*some(2, 3, 4, 5)) == (64, 90)


def test_a_vector_at_the_end_wants_the_right_side_first():
    left, right = costs(*some(50, 50, 50, 1))
    assert (left, right) == (127_500, 5_000)


def test_a_vector_at_the_beginning_wants_the_left_side_first():
    assert costs(*some(1, 50, 50, 50)) == (5_000, 127_500)


def test_the_product_is_right_for_many_shapes():
    for shape in ((2, 3, 4, 5), (5, 4, 3, 2), (7, 1, 7, 1), (1, 6, 2, 6), (3, 3, 3, 3)):
        A, B, C = some(*shape, seed=sum(shape))
        want = np.einsum("mk,kl,ln->mn", A, B, C)
        assert np.allclose(product_of_three(A, B, C), want), shape


def test_the_cheaper_way_is_taken():
    for shape, first in (
        ((9, 2, 9, 1), ((2, 9), (9, 1))),
        ((1, 9, 2, 9), ((1, 9), (9, 2))),
        ((9, 1, 9, 2), ((1, 9), (9, 2))),
        # Both ways cost 72 here, so the left side comes first.
        ((3, 6, 3, 2), ((3, 6), (6, 3))),
    ):
        Noted.seen = []
        product_of_three(*(a.view(Noted) for a in some(*shape)))
        assert len(Noted.seen) == 2 and Noted.seen[0] == first, shape


def test_no_large_matrix_is_built_in_the_middle():
    A, B, x = np.ones((1500, 2)), np.ones((2, 1500)), np.ones((1500, 1))
    tracemalloc.start()
    got = product_of_three(A, B, x)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    assert (
        np.allclose(got, 3000) and peak < 1_000_000
    )  # the matrix (1500, 1500) takes 18,000,000 bytes


def test_the_counts_are_plain_whole_numbers():
    got = costs(*some(2, 3, 4, 5))
    assert [type(c) for c in got] == [int, int]
