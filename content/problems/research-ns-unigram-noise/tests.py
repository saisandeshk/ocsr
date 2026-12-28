import time

import numpy as np
from solution import build_table, draw, noise


def owned(keep, other):
    """The probability of each word according to the table."""
    keep, other = np.asarray(keep, dtype=float), np.asarray(other)
    return (keep + np.bincount(other, weights=1 - keep, minlength=len(keep))) / len(
        keep
    )


def test_the_power_flattens_the_counts():
    np.testing.assert_allclose(noise(np.array([16, 1])), [8 / 9, 1 / 9])
    np.testing.assert_allclose(noise(np.array([3, 1]), power=1.0), [0.75, 0.25])


def test_whole_counts_are_not_cut_off():
    p = noise(np.array([2, 3, 5]))
    np.testing.assert_allclose(p.sum(), 1)
    np.testing.assert_allclose(p[2] / p[0], 2.5**0.75)


def test_every_word_owns_what_it_should():
    for p in (
        [0.5, 0.4, 0.1],
        [0.25] * 4,
        [1.0],
        [0.97, 0.01, 0.01, 0.01],
        [0.05, 0.9, 0.05],
    ):
        np.testing.assert_allclose(owned(*build_table(np.array(p))), p, atol=1e-9)


def test_a_thousand_random_words_fit_as_well():
    rng = np.random.default_rng(0)
    for V in (10, 137, 1000):
        p = noise(rng.integers(1, 10_000, size=V))
        keep, other = build_table(p)
        assert len(keep) == len(other) == V
        assert (np.asarray(keep) >= 0).all() and (np.asarray(keep) <= 1).all()
        np.testing.assert_allclose(owned(keep, other), p, atol=1e-9)


def test_the_height_decides_between_the_two_words():
    class Given:
        def integers(self, V, size):
            assert V == 2
            return np.array([0, 0, 1, 1])

        def random(self, size):
            return np.array([0.1, 0.9, 0.1, 0.9])

    words = draw(np.array([0.3, 1.0]), np.array([1, 1]), Given(), 4)
    assert np.asarray(words).tolist() == [0, 1, 1, 1]


def test_many_draws_come_close_to_the_probabilities():
    p = np.array([0.6, 0.05, 0.3, 0.05])
    words = draw(*build_table(p), np.random.default_rng(1), 200_000)
    np.testing.assert_allclose(np.bincount(words, minlength=4) / 200_000, p, atol=0.005)


def test_a_large_dictionary_is_built_in_one_pass():
    p = noise(np.random.default_rng(2).integers(1, 1000, size=200_000))
    begin = time.thread_time()
    keep, other = build_table(p)
    assert time.thread_time() - begin < 5
    np.testing.assert_allclose(owned(keep, other), p, atol=1e-9)


def test_the_probabilities_are_not_changed():
    p = np.array([0.5, 0.4, 0.1])
    build_table(p)
    assert p.tolist() == [0.5, 0.4, 0.1]
