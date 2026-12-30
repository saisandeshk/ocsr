import numpy as np

from _load import load_solution

_module = load_solution(__file__)
responsibilities, groups_from = _module.responsibilities, _module.groups_from


def _random(N=50, d=3, K=4, seed=0):
    rng = np.random.default_rng(seed)
    A = rng.normal(size=(K, d, d))
    shares = rng.uniform(0.2, 1, size=K)
    return (
        rng.normal(size=(N, d)) * 2,
        shares / shares.sum(),
        rng.normal(size=(K, d)),
        A @ A.swapaxes(1, 2) + np.eye(d),
    )


def test_the_middle_is_shared_by_the_shares():
    # Both groups are equally far away, so only their shares count.
    r, total = responsibilities(
        np.array([[0.0]]),
        np.array([0.9, 0.1]),
        np.array([[-1.0], [1.0]]),
        np.ones((2, 1, 1)),
    )
    assert np.allclose(r, [[0.9, 0.1]])
    assert isinstance(total, float) and np.isclose(
        total, -0.5 - 0.5 * np.log(2 * np.pi)
    )


def test_the_width_of_a_group_counts():
    # At 0, the density of a group that is twice as wide is half as high.
    r, _ = responsibilities(
        np.array([[0.0]]),
        np.full(2, 0.5),
        np.zeros((2, 1)),
        np.array([[[1.0]], [[4.0]]]),
    )
    assert np.allclose(r, [[2 / 3, 1 / 3]])


def test_responsibilities_against_the_definition():
    X, shares, means, covs = _random()
    r, total = responsibilities(X, shares, means, covs)
    p = np.empty((50, 4))
    for k in range(4):
        inverse, scale = (
            np.linalg.inv(covs[k]),
            np.sqrt((2 * np.pi) ** 3 * np.linalg.det(covs[k])),
        )
        for n in range(50):
            a = X[n] - means[k]
            p[n, k] = shares[k] * np.exp(-0.5 * a @ inverse @ a) / scale
    assert np.allclose(r, p / p.sum(axis=1, keepdims=True)) and np.isclose(
        total, np.log(p.sum(axis=1)).sum()
    )


def test_a_point_far_from_everything():
    with np.errstate(over="raise", invalid="raise", divide="raise"):
        r, total = responsibilities(
            np.array([[1000.0], [-1000.0]]),
            np.full(2, 0.5),
            np.array([[0.0], [0.001]]),
            np.ones((2, 1, 1)),
        )
    # The squares differ by 2 * 1000 * 0.001 = 2 (nearly), so the odds are e^1.
    p = 1 / (1 + np.e)
    assert np.allclose(r, [[p, 1 - p], [1 - p, p]], atol=1e-5) and np.isclose(
        total, -1e6, rtol=1e-3
    )


def test_a_point_in_one_group_and_far_from_the_other():
    with np.errstate(over="raise", invalid="raise", divide="raise"):
        r, total = responsibilities(
            np.zeros((1, 1)),
            np.full(2, 0.5),
            np.array([[0.0], [1000.0]]),
            np.ones((2, 1, 1)),
        )
    assert np.allclose(r, [[1, 0]])
    assert np.isclose(total, np.log(0.5) - 0.5 * np.log(2 * np.pi))


def test_sure_responsibilities_give_plain_means():
    X = np.array([[0.0, 0], [2, 0], [5, 5], [5, 7], [8, 6]])
    r = np.array([[1.0, 0], [1, 0], [0, 1], [0, 1], [0, 1]])
    shares, means, covs = groups_from(X, r)
    assert np.allclose(shares, [0.4, 0.6]) and np.allclose(means, [[1, 0], [6, 6]])
    assert np.allclose(covs, [[[1, 0], [0, 0]], np.cov(X[2:].T, bias=True)])


def test_groups_against_the_definition():
    X = _random(seed=1)[0]
    r = np.random.default_rng(1).dirichlet(np.ones(4), size=50)
    shares, means, covs = groups_from(X, r)
    assert shares.shape == (4,) and means.shape == (4, 3) and covs.shape == (4, 3, 3)
    for k in range(4):
        count = sum(r[:, k])
        mean = sum(r[n, k] * X[n] for n in range(50)) / count
        cov = (
            sum(r[n, k] * np.outer(X[n] - mean, X[n] - mean) for n in range(50)) / count
        )
        assert (
            np.isclose(shares[k], count / 50)
            and np.allclose(means[k], mean)
            and np.allclose(covs[k], cov)
        )


def test_the_total_never_falls():
    X, *groups = _random(N=80, d=2, K=3, seed=2)
    X[:30] += 6
    totals = []
    for _ in range(25):
        r, total = responsibilities(X, *groups)
        totals.append(total)
        groups = groups_from(X, r)
    assert (
        all(b >= a - 1e-9 for a, b in zip(totals, totals[1:]))
        and totals[-1] > totals[0] + 10
    )


def test_two_groups_are_found():
    rng = np.random.default_rng(3)
    X = np.vstack(
        [rng.normal([0, 0], [1, 3], (400, 2)), rng.normal([9, 0], [2, 1], (200, 2))]
    )
    groups = (
        np.full(2, 0.5),
        np.array([[3.0, 1.0], [5.0, 0.0]]),
        np.array([np.eye(2)] * 2),
    )
    for _ in range(60):
        groups = groups_from(X, responsibilities(X, *groups)[0])
    assert np.allclose(groups[0], [2 / 3, 1 / 3], atol=0.02)
    assert np.allclose(groups[1], [[0, 0], [9, 0]], atol=0.4)
    assert np.allclose(
        np.sqrt([np.diag(c) for c in groups[2]]), [[1, 3], [2, 1]], atol=0.2
    )


def test_nothing_that_is_passed_in_changes():
    arguments = _random(seed=4)
    copies = [a.copy() for a in arguments]
    r, _ = responsibilities(*arguments)
    before = r.copy()
    groups_from(arguments[0], r)
    assert all(
        np.array_equal(a, b) for a, b in zip(arguments, copies)
    ) and np.array_equal(r, before)
