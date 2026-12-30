import numpy as np

from _load import load_solution

_module = load_solution(__file__)
steering_vector, apply_steering = _module.steering_vector, _module.apply_steering
remove_direction = _module.remove_direction


def test_the_difference_of_the_means_by_hand():
    pos, neg = (
        np.array([[1.0, 5.0], [5.0, 5.0]]),
        np.array([[0.0, 0.0], [0.0, 2.0], [0.0, 1.0]]),
    )
    assert np.allclose(steering_vector(pos, neg, normalize=False), [3, 4])
    assert np.allclose(steering_vector(pos, neg), [0.6, 0.8])


def test_what_both_groups_share_cancels():
    rng = np.random.default_rng(0)
    pos, neg, shared = (
        rng.normal(size=(6, 4)),
        rng.normal(size=(9, 4)),
        100 * rng.normal(size=4),
    )
    assert np.allclose(
        steering_vector(pos + shared, neg + shared), steering_vector(pos, neg)
    )


def test_the_direction_points_to_the_property():
    v = steering_vector(np.array([[2.0, 0.0]]), np.array([[-2.0, 0.0]]))
    assert np.allclose(v, [1, 0])


def test_equal_groups_give_zeros():
    acts = np.array([[1.0, 2.0], [3.0, 0.0]])
    with np.errstate(all="raise"):
        assert steering_vector(acts, acts[::-1]).tolist() == [0, 0]


def test_steering_at_some_positions():
    resid = np.arange(8).reshape(4, 2)
    got = apply_steering(resid, np.array([0.5, -1.0]), 2.0, positions=[1, 3])
    assert np.allclose(got, [[0, 1], [3, 1], [4, 5], [7, 5]])
    assert np.allclose(
        apply_steering(resid, np.array([0.5, -1.0]), 2.0, positions=[]), resid
    )


def test_steering_at_all_positions():
    rng = np.random.default_rng(1)
    resid, v = rng.normal(size=(5, 3)), rng.normal(size=3)
    got = apply_steering(resid, v, -1.5)
    assert np.allclose(got, [row - 1.5 * v for row in resid])


def test_a_direction_of_length_one_makes_alpha_a_distance():
    rng = np.random.default_rng(2)
    resid, v = (
        rng.normal(size=(5, 3)),
        steering_vector(rng.normal(size=(4, 3)), rng.normal(size=(6, 3))),
    )
    assert np.allclose(apply_steering(resid, v, 3.0) @ v - resid @ v, 3)


def test_removing_by_hand():
    got = remove_direction(
        np.array([[3.0, 1.0], [2.0, 2.0], [-5.0, 0.0]]), np.array([1.0, 1.0])
    )
    assert np.allclose(got, [[1, -1], [0, 0], [-2.5, 2.5]])
    got = remove_direction(np.array([[3.0, 1.0], [2.0, -4.0]]), np.array([0.0, 2.0]))
    assert np.allclose(got, [[3, 0], [2, 0]])


def test_removing_leaves_only_what_is_at_a_right_angle():
    rng = np.random.default_rng(3)
    resid, v = rng.normal(size=(6, 4)), rng.normal(size=4)
    got = remove_direction(resid, v)
    assert got.shape == (6, 4) and np.allclose(got @ v, 0)
    # What was taken away is a multiple of v in each row.
    taken = resid - got
    assert np.allclose(taken, np.outer(taken @ v, v) / (v @ v))


def test_the_length_of_the_direction_does_not_matter_for_removing():
    rng = np.random.default_rng(4)
    resid, v = rng.normal(size=(3, 5)), rng.normal(size=5)
    want = remove_direction(resid, v)
    assert np.allclose(remove_direction(resid, 40 * v), want) and np.allclose(
        remove_direction(resid, -v), want
    )


def test_removing_twice_is_removing_once():
    rng = np.random.default_rng(5)
    resid, v = rng.normal(size=(3, 5)), rng.normal(size=5)
    once = remove_direction(resid, v)
    assert np.allclose(remove_direction(once, v), once)


def test_a_direction_of_zeros_removes_nothing():
    resid = np.array([[1.0, 2.0]])
    with np.errstate(all="raise"):
        assert np.array_equal(remove_direction(resid, np.zeros(2)), resid)


def test_the_stream_stays_as_it_was():
    resid, v = np.array([[1.0, 2.0], [3.0, 4.0]]), np.array([1.0, 0.0])
    apply_steering(resid, v, 2.0)
    apply_steering(resid, v, 2.0, positions=[0])
    remove_direction(resid, v)
    assert resid.tolist() == [[1, 2], [3, 4]]
