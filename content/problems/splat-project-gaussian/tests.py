import numpy as np

from _load import load_solution

mod = load_solution(__file__)
covariance, flatten = mod.covariance, mod.flatten

K = np.array([[500.0, 0, 320], [0, 400, 240], [0, 0, 1]])
I, ZERO = np.eye(3), np.zeros(3)
HALF = np.sqrt(0.5)


def turn(q):
    """The rotation of a quaternion: each axis becomes q * axis * q^-1."""

    def times(a, b):
        w = a[0] * b[0] - a[1:] @ b[1:]
        return np.array([w, *(a[0] * b[1:] + b[0] * a[1:] + np.cross(a[1:], b[1:]))])

    q = np.asarray(q, float) / np.linalg.norm(q)
    back = q * [1, -1, -1, -1]
    axes = [times(times(q, np.array([0.0, *e])), back)[1:] for e in np.eye(3)]
    return np.array(axes).T


def random_spots(seed, count=5):
    rng = np.random.default_rng(seed)
    M = rng.normal(size=(count, 3, 3)) * 0.2
    means = rng.uniform([-1, -1, 4], [1, 1, 8], size=(count, 3))
    return means, M @ M.transpose(0, 2, 1), rng


def pixel(X, R, t):
    x = K @ (R @ X + t)
    return x[:2] / x[2]


def test_an_unturned_spot_has_its_squared_sizes_on_the_diagonal():
    got = covariance(np.array([[1.0, 0, 0, 0]]), np.array([[0.5, 2, 3]]))
    assert got.shape == (1, 3, 3) and np.allclose(got, [np.diag([0.25, 4, 9])])


def test_a_quarter_turn_swaps_two_axes():
    # Around the third axis: the size along x goes to y.
    got = covariance(np.array([[HALF, 0, 0, HALF]]), np.array([[1.0, 2, 3]]))
    assert np.allclose(got, [np.diag([4, 1, 9])])


def test_many_turns_agree_with_the_product_of_quaternions():
    rng = np.random.default_rng(0)
    q, sizes = rng.normal(size=(6, 4)) * 3, rng.uniform(0.1, 2, size=(6, 3))
    want = [turn(a) @ np.diag(s**2) @ turn(a).T for a, s in zip(q, sizes)]
    assert np.allclose(covariance(q, sizes), want)


def test_a_ball_in_the_middle_becomes_an_ellipse_of_the_two_focal_lengths():
    pixels, flat = flatten(np.array([[0.0, 0, 5]]), 0.01 * I[None], K, I, ZERO)
    assert np.allclose(pixels, [[320, 240]])
    assert flat.shape == (1, 2, 2) and np.allclose(flat, [np.diag([100, 64])])


def test_a_ball_at_the_side_is_stretched_away_from_the_middle():
    # At x = 3, z = 4 its width grows by the root of 1 + (3/4)^2.
    _, flat = flatten(np.array([[3.0, 0, 4]]), 0.01 * I[None], K, I, ZERO)
    assert np.allclose(flat, [np.diag([12.5**2 * 1.25**2, 100])])


def test_the_middles_land_where_the_camera_puts_them():
    means, covs, _ = random_spots(1)
    R, t = turn([1, 0.1, -0.2, 0.3]), np.array([0.2, -0.1, 1])
    pixels, _ = flatten(means, covs, K, R, t)
    assert np.allclose(pixels, [pixel(m, R, t) for m in means])


def test_the_covariance_follows_small_steps_in_the_world():
    means, covs, _ = random_spots(2)
    R, t, h = turn([1, 0.3, 0.2, -0.1]), np.array([0.1, 0.4, 0.5]), 1e-5
    _, flat = flatten(means, covs, K, R, t)
    for m, c, got in zip(means, covs, flat):
        steps = [(pixel(m + h * e, R, t) - pixel(m - h * e, R, t)) / (2 * h) for e in I]
        J = np.array(steps).T
        assert np.allclose(got, J @ c @ J.T, rtol=1e-5)


def test_a_small_cloud_of_points_has_the_same_spread():
    means, covs, rng = random_spots(3, count=1)
    covs = covs / 400
    cloud = rng.multivariate_normal(means[0], covs[0], size=40000)
    _, flat = flatten(means, covs, K, I, ZERO)
    want = np.cov(np.array([cloud @ row for row in K[:2]]) / cloud[:, 2])
    assert np.allclose(flat[0], want, rtol=0.05, atol=0.03 * np.trace(want))


def test_what_is_passed_in_stays_as_it_was():
    means, covs, rng = random_spots(4)
    data = [means, covs, K.copy(), turn([1, 1, 0, 0]), ZERO + 0.1]
    data[4][2] = 9
    q, sizes = rng.normal(size=(2, 4)), rng.uniform(size=(2, 3))
    before = [x.copy() for x in [*data, q, sizes]]
    flatten(*data)
    covariance(q, sizes)
    assert all(np.array_equal(x, old) for x, old in zip([*data, q, sizes], before))
