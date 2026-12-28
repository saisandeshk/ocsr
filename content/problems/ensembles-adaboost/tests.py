import numpy as np

from _load import load_solution

_module = load_solution(__file__)
adaboost_train = _module.adaboost_train
adaboost_predict = _module.adaboost_predict
_trees = load_solution("decision-trees-best-split-minimal-tree")
build_tree, predict_tree = _trees.build_tree, _trees.predict_tree

X = np.arange(9.0)[:, None]
Y = np.array([-1, -1, 1, 1, 1, 1, 1, -1, -1])


def says(label):
    return {"leaf": True, "prediction": label}


def rounds(ensemble, X, y, seed, max_depth):
    """Goes through the rounds again: the tree that should have come out
    of each, and its say."""
    rng, weights = np.random.default_rng(seed), np.full(len(X), 1 / len(X))
    for tree, alpha in ensemble:
        rows = rng.choice(len(X), size=len(X), p=weights)
        wrong = predict_tree(tree, X) != y
        error = np.clip(weights[wrong].sum(), 1e-10, 1 - 1e-10)
        yield (
            tree,
            build_tree(X[rows], y[rows], max_depth),
            alpha,
            np.log((1 - error) / error) / 2,
        )
        weights = np.where(wrong, weights * np.exp(alpha), weights * np.exp(-alpha))
        weights /= weights.sum()


def test_the_votes_count_by_their_weight():
    ensemble = [(says(1), 0.9), (says(-1), 0.4), (says(-1), 0.3)]
    assert adaboost_predict(ensemble, X[:2]).tolist() == [1, 1]
    assert adaboost_predict([*ensemble, (says(-1), 0.5)], X[:2]).tolist() == [-1, -1]


def test_a_tree_that_is_mostly_wrong_votes_against_itself():
    assert adaboost_predict([(says(1), -0.7), (says(1), 0.2)], X[:1]).tolist() == [-1]


def test_a_vote_of_0_means_1():
    assert adaboost_predict([(says(1), 0.5), (says(-1), 0.5)], X[:1]).tolist() == [1]


def test_the_first_round_by_hand():
    # The rows that are drawn have the border at 1, and two of nine rows are wrong then:
    # ln(7 / 2) / 2.
    ((tree, alpha),) = adaboost_train(X, Y, n_rounds=1, seed=0)
    assert tree["threshold"] == 1.0
    assert np.isclose(alpha, np.log(7 / 2) / 2)


def test_every_say_follows_from_the_weights_so_far():
    ensemble = adaboost_train(X, Y, n_rounds=8, seed=1)
    assert len(ensemble) == 8
    for i, (_, _, alpha, want) in enumerate(rounds(ensemble, X, Y, 1, 1)):
        assert np.isclose(alpha, want), f"round {i + 1}: {alpha} instead of {want}"


def test_every_tree_learns_from_the_rows_that_were_drawn():
    ensemble = adaboost_train(X, Y, n_rounds=6, max_depth=2, seed=3)
    for i, (tree, want, _, _) in enumerate(rounds(ensemble, X, Y, 3, 2)):
        assert tree == want, f"round {i + 1}"


def test_a_tree_without_a_mistake_has_a_finite_say():
    y = np.array([-1, -1, -1, -1, 1, 1, 1, 1, 1])
    ensemble = adaboost_train(X, y, n_rounds=5, seed=2)
    assert all(np.isfinite(alpha) for _, alpha in ensemble)
    assert max(alpha for _, alpha in ensemble) < 12


def test_many_poor_trees_say_what_one_cannot():
    for seed in range(5):
        one, many = (adaboost_train(X, Y, n, seed=seed) for n in (1, 20))
        assert (adaboost_predict(one, X) != Y).sum() >= 2
        assert np.array_equal(adaboost_predict(many, X), Y)


def test_the_labels_are_left_as_they_were():
    X2, y = X.copy(), Y.copy()
    adaboost_train(X2, y, n_rounds=3, seed=0)
    assert np.array_equal(X2, X) and np.array_equal(y, Y)
