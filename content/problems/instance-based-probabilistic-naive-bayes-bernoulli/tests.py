import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
bernoulli_fit, bernoulli_posteriors = mod.bernoulli_fit, mod.bernoulli_posteriors


def mails(seed, N=60, D=7, K=3):
    rng = np.random.default_rng(seed)
    y = np.concatenate([np.arange(K), rng.integers(0, K, size=N - K)])
    p = rng.uniform(0.1, 0.9, size=(K, D))
    return (rng.random((N, D)) < p[y]).astype(int), y


def test_counts_of_a_small_table():
    X = np.array([[1, 0, 1], [1, 0, 0], [0, 1, 1]])
    shares, p = bernoulli_fit(X, np.array([0, 0, 1]))
    assert np.allclose(shares, [2 / 3, 1 / 3])
    assert np.allclose(p, [[3 / 4, 1 / 4, 2 / 4], [1 / 3, 2 / 3, 2 / 3]])


def test_a_smaller_alpha_trusts_the_counts_more():
    p = bernoulli_fit(np.array([[1], [1], [0]]), np.array([0, 0, 1]), alpha=0.1)[1]
    assert np.allclose(p, [[2.1 / 2.2], [0.1 / 1.2]])


def test_present_and_absent_words_by_hand():
    shares, p = np.array([0.5, 0.5]), np.array([[0.2, 0.5], [0.8, 0.5]])
    got = bernoulli_posteriors(np.array([[1, 0], [0, 1]]), shares, p)
    assert np.allclose(got, [[0.2, 0.8], [0.8, 0.2]])


def test_each_probability_agrees_with_a_product():
    X, y = mails(0)
    shares, p = bernoulli_fit(X, y, alpha=0.5)
    got = bernoulli_posteriors(X, shares, p)
    want = np.array(
        [
            [
                shares[k] * np.prod([q if v else 1 - q for v, q in zip(x, p[k])])
                for k in range(3)
            ]
            for x in X
        ]
    )
    assert got.shape == (60, 3) and np.allclose(
        got, want / want.sum(axis=1, keepdims=True)
    )


def test_a_rare_class_needs_more_evidence():
    p = np.array([[0.1], [0.9]])
    assert np.allclose(
        bernoulli_posteriors(np.array([[1]]), np.array([0.9, 0.1]), p), [[0.5, 0.5]]
    )


def test_thousands_of_words_do_not_end_in_zero():
    rng = np.random.default_rng(1)
    p = np.array([np.full(5000, 0.5), np.full(5000, 0.52)])
    X = (rng.random((2, 5000)) < 0.5).astype(int)
    got = bernoulli_posteriors(X, np.array([0.5, 0.5]), p)
    ones = X.sum(axis=1)
    odds = np.exp(ones * np.log(1.04) + (5000 - ones) * np.log(0.96))
    assert np.allclose(got[:, 1], odds / (1 + odds)) and np.allclose(got.sum(axis=1), 1)


def test_thousands_of_words_that_all_say_the_same():
    p = np.array([np.full(5000, 0.1), np.full(5000, 0.9)])
    X = np.array([np.ones(5000, dtype=int), np.zeros(5000, dtype=int)])
    got = bernoulli_posteriors(X, np.array([0.5, 0.5]), p)
    assert np.allclose(got, [[0, 1], [1, 0]])


def test_a_repeated_column_makes_it_too_sure():
    sure = [
        bernoulli_posteriors(
            np.ones((1, n)), np.full(2, 0.5), np.repeat([[0.4], [0.6]], n, axis=1)
        )[0, 1]
        for n in (1, 10)
    ]
    assert (
        sure == pytest.approx([0.6, 0.6**10 / (0.6**10 + 0.4**10)]) and sure[1] > 0.98
    )


def test_it_agrees_with_scikit_learn():
    naive_bayes = pytest.importorskip("sklearn.naive_bayes")
    X, y = mails(2, N=80, D=12)
    model = naive_bayes.BernoulliNB(alpha=0.7).fit(X, y)
    assert np.allclose(
        bernoulli_posteriors(X, *bernoulli_fit(X, y, 0.7)), model.predict_proba(X)
    )


def test_the_mails_stay_as_they_are():
    X, y = mails(3)
    copies = X.copy(), y.copy()
    bernoulli_posteriors(X, *bernoulli_fit(X, y))
    assert np.array_equal(X, copies[0]) and np.array_equal(y, copies[1])
