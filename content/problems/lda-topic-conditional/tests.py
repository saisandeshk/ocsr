import numpy as np

from _load import load_solution

mod = load_solution(__file__)
topic_conditional, sweep, estimates = mod.topic_conditional, mod.sweep, mod.estimates


class Recorder:
    """Draws the topics that one wants, and writes down
    with which probabilities it was asked."""

    def __init__(self, answers):
        self.answers, self.asked = list(answers), []

    def choice(self, K, p):
        assert K == len(p)
        self.asked.append(np.array(p))
        return self.answers.pop(0)


def corpus(seed, texts=20, length=15):
    """Texts from two topics that share the word 0."""
    rng = np.random.default_rng(seed)
    kind = np.arange(texts) % 2
    docs = np.repeat(np.arange(texts), length)
    words = np.where(
        rng.random(len(docs)) < 0.2,
        0,
        1 + 3 * kind[docs] + rng.integers(0, 3, size=len(docs)),
    )
    return docs, words, kind


def test_the_formula_for_one_place():
    got = topic_conditional(
        np.array([2.0, 0.0]), np.array([1.0, 3.0]), np.array([4.0, 6.0]), 0.5, 0.1, V=10
    )
    a, b = 2.5 * 1.1 / 5, 0.5 * 3.1 / 7
    assert np.allclose(got, [a / (a + b), b / (a + b)])


def test_without_any_counts_all_topics_are_equal():
    assert np.allclose(
        topic_conditional(np.zeros(4), np.zeros(4), np.zeros(4), 0.1, 0.2, 7), 0.25
    )


def test_a_place_does_not_vote_for_itself():
    # One text with two places. For the first one, only the second one counts.
    rng = Recorder([1, 1])
    got = sweep(
        np.array([0, 0]), np.array([0, 1]), np.array([0, 0]), 2, 2, 1.0, 1.0, rng
    )
    first = np.array([2 * 1 / 3, 1 * 1 / 2])
    # The second one then sees that the first has gone to topic 1.
    second = np.array([1 * 1 / 2, 2 * 1 / 3])
    assert np.allclose(
        rng.asked, [first / first.sum(), second / second.sum()]
    ) and got.tolist() == [1, 1]


def test_every_draw_sees_the_counts_of_that_moment():
    draws = np.random.default_rng(0)
    docs, words, topics = (
        np.repeat([0, 1, 2], 4),
        draws.integers(0, 5, size=12),
        draws.integers(0, 3, size=12),
    )
    answers = draws.integers(0, 3, size=12).tolist()
    rng, now = Recorder(answers), topics.tolist()
    sweep(docs, words, topics, 3, 5, 0.3, 0.2, rng)
    for i in range(12):
        others = [j for j in range(12) if j != i]
        weight = []
        for k in range(3):
            n = sum(docs[j] == docs[i] and now[j] == k for j in others)
            m = sum(words[j] == words[i] and now[j] == k for j in others)
            weight.append(
                (n + 0.3) * (m + 0.2) / (sum(now[j] == k for j in others) + 1.0)
            )
        assert np.allclose(rng.asked[i], np.array(weight) / sum(weight))
        now[i] = answers[i]


def test_shares_of_topics_and_words():
    docs, words, topics = (
        np.array([0, 0, 0, 1]),
        np.array([0, 2, 2, 1]),
        np.array([0, 1, 1, 0]),
    )
    theta, phi = estimates(docs, words, topics, 3, 4, 0.5, 0.1)
    assert np.allclose(
        theta, [[1.5 / 4.5, 2.5 / 4.5, 0.5 / 4.5], [1.5 / 2.5, 0.5 / 2.5, 0.5 / 2.5]]
    )
    assert np.allclose(
        phi,
        [
            [1.1 / 2.4, 1.1 / 2.4, 0.1 / 2.4, 0.1 / 2.4],
            [0.1 / 2.4, 0.1 / 2.4, 2.1 / 2.4, 0.1 / 2.4],
            [0.25] * 4,
        ],
    )


def test_the_two_kinds_of_texts_are_found():
    docs, words, kind = corpus(1)
    rng = np.random.default_rng(2)
    topics = rng.integers(0, 2, size=len(docs))
    for _ in range(60):
        topics = sweep(docs, words, topics, 2, 7, 0.1, 0.1, rng)
    theta, phi = estimates(docs, words, topics, 2, 7, 0.1, 0.1)
    found = theta.argmax(axis=1)
    assert (found == kind).all() or (found == 1 - kind).all()
    # The shared word is at home in both topics, the others in one.
    assert phi[:, 0].min() > 0.05 and phi[:, 1:].min(axis=0).max() < 0.03


def test_the_lists_stay_as_they_are():
    docs, words, _ = corpus(3, texts=4)
    topics = np.zeros(len(docs), dtype=int)
    copies = docs.copy(), words.copy()
    got = sweep(docs, words, topics, 3, 7, 0.5, 0.5, np.random.default_rng(0))
    estimates(docs, words, topics, 3, 7, 0.5, 0.5)
    assert (
        not topics.any()
        and got.any()
        and np.array_equal(docs, copies[0])
        and np.array_equal(words, copies[1])
    )


def test_the_same_generator_gives_the_same_topics():
    docs, words, _ = corpus(4, texts=6)
    topics = np.zeros(len(docs), dtype=int)
    a, b = (
        sweep(docs, words, topics, 2, 7, 0.1, 0.1, np.random.default_rng(5))
        for _ in range(2)
    )
    assert np.array_equal(a, b)
