import numpy as np

from _load import load_solution

_module = load_solution(__file__)
scale_and_filter_logits, sample_next_tokens = (
    _module.scale_and_filter_logits,
    _module.sample_next_tokens,
)


class _Fixed:
    """Gives the numbers that it was made with, in place of random ones."""

    def __init__(self, *numbers):
        self.numbers = np.array(numbers)

    def random(self, size):
        assert np.prod(size) == len(self.numbers), "one number for each text"
        return self.numbers.reshape(size)


INF = np.inf


def test_the_temperature_alone():
    assert np.allclose(
        scale_and_filter_logits(np.array([1.0, 2, 4]), 0.5, None), [2, 4, 8]
    )


def test_only_the_best_stay():
    got = scale_and_filter_logits(np.array([1.0, 5, 3, 4, 0]), 2.0, 2)
    assert np.array_equal(got, [-INF, 2.5, -INF, 2, -INF])


def test_each_row_has_its_own_border():
    logits = np.array([[1.0, 2, 3], [30, 10, 20], [-7, -8, -9]])
    got = scale_and_filter_logits(logits, 1.0, 2)
    assert np.array_equal(got, [[-INF, 2, 3], [30, -INF, 20], [-7, -8, -INF]])
    assert np.array_equal(scale_and_filter_logits(logits[None], 1.0, 2), got[None])


def test_equal_scores_at_the_border_all_stay():
    assert np.array_equal(
        scale_and_filter_logits(np.array([1.0, 4, 4, 0, 5]), 1.0, 2),
        [-INF, 4, 4, -INF, 5],
    )


def test_a_large_k_keeps_everything():
    logits = np.array([[1.0, 2, 3]])
    for k in (3, 4, 1000):
        assert np.array_equal(scale_and_filter_logits(logits, 1.0, k), logits)


def test_the_number_decides_the_word():
    logits = np.log(np.array([[0.2, 0.4, 0.15, 0.25]] * 6))
    got = sample_next_tokens(
        logits, 1.0, None, _Fixed(0.0, 0.19, 0.41, 0.61, 0.76, 0.999)
    )
    assert got.tolist() == [0, 0, 1, 2, 3, 3] and np.issubdtype(got.dtype, np.integer)


def test_shares_after_filter_and_temperature():
    # Scores 2 log 3 and 0 at the temperature 2: probabilities 3/4 and 1/4.
    # The third word is out.
    logits = np.repeat([[0.0, -5.0, 2 * np.log(3)]], 4, axis=0)
    got = sample_next_tokens(logits, 2.0, 2, _Fixed(0.0, 0.24, 0.26, 0.99))
    assert got.tolist() == [0, 0, 2, 2]


def test_a_word_without_probability_is_never_drawn():
    # u = 0 must not pick word 0, and the largest number below 1 must not pick the last
    # word, nor fall out.
    below = np.nextafter(1.0, 0.0)
    rng = np.random.default_rng(0)
    for _ in range(200):
        logits = rng.normal(size=(2, 12)) * 3
        logits[:, 0] = logits[:, -1] = -1000
        got = sample_next_tokens(logits, 1.0, 10, _Fixed(0.0, below))
        assert got[0] == 1 and got[1] == 10


def test_every_text_has_a_draw_of_its_own():
    logits = np.log(np.array([[0.5, 0.3, 0.2]]))
    drawn = sample_next_tokens(
        np.repeat(logits, 20000, axis=0), 1.0, None, np.random.default_rng(1)
    )
    assert drawn.shape == (20000,)
    assert np.allclose(
        np.bincount(drawn, minlength=3) / 20000, [0.5, 0.3, 0.2], atol=0.015
    )


def test_one_word_is_the_best_word():
    logits = np.random.default_rng(2).normal(size=(50, 30))
    got = sample_next_tokens(logits, 3.0, 1, np.random.default_rng(3))
    assert np.array_equal(got, logits.argmax(axis=1))


def test_the_seed_decides_and_the_scores_stay():
    logits = np.random.default_rng(4).normal(size=(50, 30))
    before = logits.copy()
    first, second = (
        sample_next_tokens(logits, 1.0, 5, np.random.default_rng(9)) for _ in range(2)
    )
    assert np.array_equal(first, second) and np.array_equal(logits, before)
