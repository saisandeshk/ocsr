import math
import random

import pytest

from _load import load_solution

Times = load_solution(__file__).Times


def filled(values, growth=1.05):
    t = Times(growth)
    for v in values:
        t.add(v)
    return t


def exact(values, q):
    values = sorted(values)
    return values[max(math.ceil(q / 100 * len(values)) - 1, 0)]


def test_a_time_falls_into_the_box_that_ends_above_it():
    assert math.isclose(filled([3.0], growth=2).percentile(50), 4)
    assert math.isclose(filled([0.3], growth=2).percentile(50), 0.5)
    assert math.isclose(filled([5.0], growth=2).percentile(100), 8)


def test_the_boxes_are_counted_from_the_smallest():
    t = filled([1.5, 3.0, 3.5, 100.0], growth=2)
    assert [t.percentile(q) for q in (25, 26, 75, 76, 100)] == [2, 4, 4, 128, 128]


def test_every_percentile_is_right_up_to_one_box():
    rng = random.Random(0)
    values = [rng.lognormvariate(-3, 1.5) for _ in range(5000)]
    t = filled(values)
    for q in (1, 25, 50, 90, 99, 99.9, 100):
        want = exact(values, q)
        assert want * 0.999 <= t.percentile(q) <= want * 1.0501, q


def test_two_merged_ones_are_like_one():
    rng = random.Random(1)
    a, b = ([rng.expovariate(r) for _ in range(n)] for r, n in ((100, 3000), (2, 40)))
    one, two, both = filled(a), filled(b), filled(a + b)
    one.merge(two)
    assert all(
        math.isclose(one.percentile(q), both.percentile(q))
        for q in (10, 50, 95, 98, 99, 100)
    )


def test_merging_leaves_the_other_one_alone():
    a, b = filled([1.5] * 3, 2), filled([30.0], 2)
    a.merge(b)
    a.merge(b)
    assert b.percentile(100) == 32 and b.percentile(1) == 32
    assert [a.percentile(q) for q in (60, 61)] == [2, 32]


def test_the_number_of_requests_counts_in_a_merge():
    many, few = filled([0.01] * 990), filled([1.0] * 10)
    many.merge(few)
    assert many.percentile(99) < 0.011 and many.percentile(99.1) > 0.99


def test_different_boxes_are_not_mixed():
    with pytest.raises(ValueError):
        filled([1.0], 2).merge(filled([1.0], 1.5))


def test_an_empty_histogram_has_no_percentile():
    with pytest.raises(ValueError):
        Times().percentile(50)
    t = filled([2.5], 2)
    t.merge(Times(2))
    assert t.percentile(50) == 4
