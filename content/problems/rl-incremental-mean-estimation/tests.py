import math
import random

from _load import load_solution

mod = load_solution(__file__)
update, merge = mod.update_incremental_mean, mod.merge_means


def test_the_first_value_is_the_mean():
    assert update(0.0, 0, 7.0) == 7.0


def test_the_first_estimate_has_no_weight():
    assert update(123.0, 0, 7.0) == 7.0
    assert update(math.nan, 0, 7.0) == 7.0


def test_one_more_value_moves_the_mean():
    assert math.isclose(update(2.0, 3, 6.0), 3.0)
    assert math.isclose(update(10.0, 1, 0.0), 5.0)


def test_a_value_like_the_mean_changes_nothing():
    assert math.isclose(update(0.25, 40, 0.25), 0.25)


def test_a_long_row_gives_the_same_as_the_sum():
    values = [random.Random(1).gauss(5, 2) for _ in range(500)]
    mean = 0.0
    for i, x in enumerate(values):
        mean = update(mean, i, x)
    assert math.isclose(mean, sum(values) / len(values), rel_tol=1e-9)


def test_parts_are_weighed_by_their_counts():
    mean, count = merge((1.0, 1), (4.0, 2))
    assert count == 3 and math.isclose(mean, 3.0)
    mean, count = merge((0.02, 5_000_000), (0.9, 5))
    assert count == 5_000_005 and math.isclose(mean, (100_000 + 4.5) / 5_000_005)


def test_an_empty_part_changes_nothing():
    for empty in ((0.0, 0), (99.0, 0), (math.nan, 0)):
        assert merge(empty, (4.0, 2)) == (4.0, 2)
        assert merge((4.0, 2), empty) == (4.0, 2)


def test_two_empty_parts_are_empty():
    assert merge((math.nan, 0), (3.0, 0)) == (0.0, 0)


def test_merging_one_value_is_the_update():
    mean, count = merge((2.5, 7), (4.0, 1))
    assert count == 8 and math.isclose(mean, update(2.5, 7, 4.0))
