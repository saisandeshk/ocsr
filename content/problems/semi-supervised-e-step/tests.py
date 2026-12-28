import numpy as np

from _load import load_solution

mod = load_solution(__file__)
known_responsibilities, semi_em = mod.known_responsibilities, mod.semi_em


def first(X, y, K=2):
    means = np.array([X[y == k].mean(axis=0) for k in range(K)])
    return np.full(K, 1 / K), means, np.tile(np.eye(X.shape[1]), (K, 1, 1))


def heaps(seed, N=200, labels=4, K=2):
    rng = np.random.default_rng(seed)
    truth = np.arange(N) % K
    return (
        rng.normal(size=(N, 2)) + 3.5 * truth[:, None],
        truth,
        np.where(np.arange(N) < labels, truth, -1),
    )


def test_a_label_is_not_questioned():
    # The last row lies in the middle of group 0 and is labeled 1.
    X, y = np.array([[0.0], [5.0], [2.5], [0.0]]), np.array([0, 1, -1, 1])
    model = np.array([0.5, 0.5]), np.array([[0.0], [5.0]]), np.ones((2, 1, 1))
    assert np.allclose(
        known_responsibilities(X, y, model), [[1, 0], [0, 1], [0.5, 0.5], [0, 1]]
    )


def test_without_a_label_the_mixture_decides():
    X, y = np.array([[1.0], [2.0]]), np.array([-1, -1])
    model = np.array([0.8, 0.2]), np.array([[0.0], [4.0]]), np.array([[[1.0]], [[4.0]]])
    dens = np.exp(-(X**2) / 2) * 0.8, np.exp(-((X - 4) ** 2) / 8) / 2 * 0.2
    want = np.hstack(dens) / np.hstack(dens).sum(axis=1, keepdims=True)
    assert np.allclose(known_responsibilities(X, y, model), want)


def test_the_weight_is_for_rows_without_a_label():
    X, truth, y = heaps(0)
    full, light = (known_responsibilities(X, y, first(X, y), w) for w in (1.0, 0.25))
    assert np.allclose(light[y < 0], 0.25 * full[y < 0]) and np.allclose(
        light[y >= 0], np.eye(2)[truth[:4]]
    )


def test_one_round_by_hand():
    X, y = np.array([[0.0], [2.0], [6.0], [1.0]]), np.array([0, 0, 1, -1])
    model = np.array([0.5, 0.5]), np.array([[1.0], [1.0]]), np.ones((2, 1, 1))
    # The last row is half of each, and counts a half: a quarter for each group.
    shares, means, covs = semi_em(X, y, model, 1, weight=0.5)
    assert np.allclose(shares, [2.25 / 3.5, 1.25 / 3.5]) and np.allclose(
        means, [[1.0], [6.25 / 1.25]]
    )
    assert np.allclose(covs[0], [[(1 + 1 + 0) / 2.25]]) and np.allclose(
        covs[1], [[(1 * 1 + 0.25 * 16) / 1.25]]
    )


def test_the_shares_add_up_to_one_for_every_weight():
    X, _, y = heaps(1)
    for weight in (0.0, 0.01, 0.5, 1.0):
        y2 = np.where(np.arange(200) < 40, np.arange(200) % 2, -1) if weight == 0 else y
        assert np.isclose(semi_em(X, y2, first(X, y2), 3, weight)[0].sum(), 1)


def test_rows_without_labels_help_if_the_classes_are_heaps():
    X, truth, y = heaps(2, N=400)
    y = np.where(np.arange(400) < 2, truth, -1)
    X[:2] += [[1.2, -1.2], [-0.8, 1.0]]
    nearest = lambda means: (
        ((X[:, None] - means) ** 2).sum(axis=2).argmin(axis=1) == truth
    ).mean()
    begin = first(X, y)
    assert nearest(semi_em(X, y, begin, 40)[1]) > max(0.97, nearest(begin[1]) + 0.01)


def test_strangers_among_them_do_harm():
    rng, truth = np.random.default_rng(3), np.arange(300) % 2
    X = np.vstack(
        [
            rng.normal(size=(300, 2)) + 3 * truth[:, None] * [1, 0],
            rng.normal(size=(300, 2)) + [0, 8],
        ]
    )
    y = np.append(np.where(np.arange(300) < 20, truth, -1), np.full(300, -1))
    scores = []
    for weight in (0.0, 1.0):
        model = semi_em(X, y, first(X, y), 50, weight)
        answers = known_responsibilities(X[:300], np.full(300, -1), model).argmax(
            axis=1
        )
        scores.append((answers == truth).mean())
    assert scores[0] > 0.85 and scores[1] < 0.65


def test_no_rounds_and_nothing_is_changed():
    X, _, y = heaps(4)
    model = first(X, y)
    copies = X.copy(), y.copy(), [part.copy() for part in model]
    assert all(np.array_equal(a, b) for a, b in zip(semi_em(X, y, model, 0), model))
    semi_em(X, y, model, 2, 0.5)
    assert np.array_equal(X, copies[0]) and np.array_equal(y, copies[1])
    assert all(np.array_equal(a, b) for a, b in zip(model, copies[2]))
