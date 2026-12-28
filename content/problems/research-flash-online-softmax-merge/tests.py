import math
import warnings
from functools import reduce

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
summary = _module.summary
merge = _module.merge


def same(a, b):
    return np.isclose(a[0], b[0]) and np.isclose(a[1], b[1]) and np.allclose(a[2], b[2])


def test_a_summary_by_hand():
    m, l, o = summary(np.array([0.0, math.log(3)]), np.array([[3.0, 0.0], [6.0, 1.0]]))
    assert (
        np.isclose(m, math.log(3))
        and np.isclose(l, 4 / 3)
        and np.allclose(o, [7, 1])
        and o.shape == (2,)
    )
    assert isinstance(m, float) and isinstance(l, float)


def test_merging_by_hand():
    # The first block counts half as much as it did on its own.
    got = merge((0.0, 1.0, np.array([4.0])), (math.log(2), 3.0, np.array([5.0])))
    assert same(got, (math.log(2), 3.5, np.array([7.0])))


def test_two_blocks_give_the_same_as_all_at_once():
    rng = np.random.default_rng(0)
    scores, values = 3 * rng.normal(size=10), rng.normal(size=(10, 4))
    for cut in (1, 5, 9):
        got = merge(
            summary(scores[:cut], values[:cut]), summary(scores[cut:], values[cut:])
        )
        assert same(got, summary(scores, values)), cut


def test_the_quotient_is_the_mean_with_softmax_weights():
    rng = np.random.default_rng(1)
    scores, values = rng.normal(size=7), rng.normal(size=(7, 3))
    _, l, o = merge(summary(scores[:2], values[:2]), summary(scores[2:], values[2:]))
    p = np.exp(scores) / np.exp(scores).sum()
    assert np.allclose(o / l, sum(p[i] * values[i] for i in range(7)))


def test_the_order_of_merging_makes_no_difference():
    rng = np.random.default_rng(2)
    parts = [
        summary(5 * rng.normal(size=n), rng.normal(size=(n, 2))) for n in (1, 4, 2, 6)
    ]
    a, b, c, d = parts
    assert same(reduce(merge, parts), reduce(merge, parts[::-1])) and same(
        merge(merge(a, b), merge(c, d)), reduce(merge, parts)
    )


def test_scores_of_any_size():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        a = summary(np.array([5000.0, 5000.0]), np.array([[1.0], [3.0]]))
        b = summary(np.array([-5000.0]), np.array([[100.0]]))
        assert same(a, (5000, 2, np.array([4.0]))) and same(
            b, (-5000, 1, np.array([100.0]))
        )
        assert same(merge(a, b), a) and same(merge(b, a), a)


def test_the_parts_stay_as_they_were():
    a, b = (
        summary(np.array([1.0]), np.array([[2.0]])),
        summary(np.array([3.0]), np.array([[4.0]])),
    )
    merge(a, b)
    assert same(a, (1, 1, np.array([2.0]))) and same(b, (3, 1, np.array([4.0])))
