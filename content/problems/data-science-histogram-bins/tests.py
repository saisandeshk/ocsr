import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
box_width, histogram = mod.box_width, mod.histogram


def test_the_rule_with_round_numbers():
    # 1,000 values from 0 to 999: the quartiles are 249.75 and 749.25.
    assert box_width(np.arange(1000.0)) == pytest.approx(2 * 499.5 / 10)


def test_one_wild_value_hardly_changes_the_width():
    x = np.random.default_rng(1).normal(size=999)
    assert box_width(np.append(x, 1e6)) == pytest.approx(box_width(x), rel=0.02)


def test_values_are_counted_in_their_boxes():
    edges, counts = histogram(np.array([0.5, 1.5, 1.7, 3.9]), 1)
    assert edges.tolist() == [0, 1, 2, 3, 4] and counts.tolist() == [1, 2, 0, 1]


def test_edges_are_multiples_of_the_width():
    edges, counts = histogram(np.array([7.0, 11.0, 12.0]), 2.5)
    assert edges.tolist() == [5, 7.5, 10, 12.5] and counts.tolist() == [1, 0, 2]


def test_a_value_on_an_edge_goes_to_the_right():
    edges, counts = histogram(np.array([2.0, 4.0]), 2)
    assert edges.tolist() == [2, 4, 6] and counts.tolist() == [1, 1]


def test_negative_values_have_boxes_too():
    edges, counts = histogram(np.array([-0.5, 0.5, -1.5, 0.7]), 1)
    assert edges.tolist() == [-2, -1, 0, 1] and counts.tolist() == [1, 1, 2]


def test_one_value_makes_one_box():
    edges, counts = histogram(np.array([3.3]), 0.5)
    assert np.allclose(edges, [3, 3.5]) and counts.tolist() == [1]


def test_nothing_gets_lost_and_numpy_agrees():
    x = np.random.default_rng(2).normal(10, 3, 5000)
    edges, counts = histogram(x, 0.7)
    assert (
        counts.sum() == 5000
        and counts.dtype.kind == "i"
        and len(edges) == len(counts) + 1
    )
    assert np.array_equal(counts, np.histogram(x, edges)[0]) and np.allclose(
        np.diff(edges), 0.7
    )
