import math

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
mutual_information = _module.mutual_information
bits_about = _module.bits_about


def H(p):
    p = np.asarray(p, float).ravel()
    p = p[p > 0]
    return -np.sum(p * np.log2(p))


def test_two_coins_that_always_agree():
    got = mutual_information(np.array([[0.5, 0.0], [0.0, 0.5]]))
    assert np.isclose(got, 1) and isinstance(got, float)


def test_independent_columns_tell_nothing():
    joint = np.outer([0.2, 0.3, 0.5], [0.6, 0.4])
    assert 0 <= mutual_information(joint) < 1e-12


def test_a_table_that_is_not_square():
    joint = np.array([[0.1, 0.2, 0.1], [0.3, 0.0, 0.3]])
    want = H(joint.sum(axis=0)) + H(joint.sum(axis=1)) - H(joint)
    assert np.isclose(mutual_information(joint), want)
    assert np.isclose(mutual_information(joint.T), want)


def test_another_base_is_another_unit():
    joint = np.array([[0.5, 0.0], [0.0, 0.5]])
    assert np.isclose(mutual_information(joint, base=np.e), math.log(2))


def test_a_connection_that_no_line_can_show():
    x = np.array([-2, -1, 0, 1, 2] * 4)
    y = x**2
    assert np.isclose(np.corrcoef(x, y)[0, 1], 0)
    # Knowing x, one knows y. So all the entropy of y is told.
    assert np.isclose(bits_about(x, y), H([0.4, 0.4, 0.2]))


def test_pairs_are_counted():
    x = np.array(["a", "a", "a", "b", "b", "b", "b", "b"])
    y = np.array([7, 7, 9, 9, 9, 9, 7, 8])
    joint = np.array([[2, 0, 1], [1, 1, 3]]) / 8
    assert np.isclose(
        bits_about(x, y), H(joint.sum(axis=0)) + H(joint.sum(axis=1)) - H(joint)
    )


def test_the_names_of_the_labels_play_no_part():
    rng = np.random.default_rng(0)
    x, y = rng.integers(0, 3, size=60), rng.integers(0, 2, size=60)
    names = np.array(["zebra", "ape", "cat"])
    assert np.isclose(bits_about(x, y), bits_about(names[x], 100 - 50 * y))


def test_two_switches_alone_tell_nothing_and_together_all():
    a, b = np.array([0, 0, 1, 1]), np.array([0, 1, 0, 1])
    lamp = a ^ b
    assert np.isclose(bits_about(a, lamp), 0) and np.isclose(bits_about(b, lamp), 0)
    assert np.isclose(bits_about(2 * a + b, lamp), 1)


def test_nothing_is_changed():
    joint, x, y = (
        np.array([[0.4, 0.1], [0.1, 0.4]]),
        np.array([3, 1, 3]),
        np.array([1, 1, 0]),
    )
    mutual_information(joint)
    bits_about(x, y)
    assert (
        joint.tolist() == [[0.4, 0.1], [0.1, 0.4]]
        and x.tolist() == [3, 1, 3]
        and y.tolist() == [1, 1, 0]
    )
