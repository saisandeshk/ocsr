import numpy as np

from _load import load_solution

_module = load_solution(__file__)
perplexity, perplexity_from_logits, corpus_perplexity = (
    _module.perplexity,
    _module.perplexity_from_logits,
    _module.corpus_perplexity,
)


def _text(T, seed, V=9, scale=2.0):
    rng = np.random.default_rng(seed)
    return rng.normal(size=(T, V)) * scale, rng.integers(0, V, size=T)


def test_a_few_values_by_hand():
    assert perplexity(0.0) == 1 and np.isclose(perplexity(np.log(25)), 25)
    assert np.isclose(perplexity(3.2), 24.5325) and isinstance(
        perplexity(np.float64(1.0)), float
    )


def test_a_model_without_a_clue_hesitates_among_all_words():
    assert np.isclose(
        perplexity_from_logits(np.zeros((2, 5, 37)), np.zeros((2, 5), int)), 37
    )


def test_the_inverse_of_the_geometric_mean():
    # The right words get the probabilities 1/2 and 1/8: the geometric mean is 1/4.
    logits = np.log(np.array([[0.5, 0.5, 1e-300], [0.125, 0.5, 0.375], [1, 1, 1]]))
    assert np.isclose(perplexity_from_logits(logits, np.array([2, 1, 0])), 4)


def test_sure_and_wrong_is_worse_than_no_clue():
    logits = np.zeros((3, 4))
    logits[:, 0] = 10
    assert perplexity_from_logits(logits, np.array([0, 1, 2])) > 1000


def test_one_text_is_its_own_collection():
    text = _text(6, 0)
    assert np.isclose(corpus_perplexity([text]), perplexity_from_logits(*text))


def test_two_texts_by_hand():
    # Three words with p = 1/2 and one with p = 1/32: 8 bits over 4 words.
    long = np.log(np.full((4, 2), 0.5)), np.array([0, 1, 1, 0])
    short = np.log(np.array([[31 / 32, 1 / 32], [0.5, 0.5]])), np.array([0, 1])
    assert np.isclose(corpus_perplexity([long, short]), 4)


def test_every_word_has_the_same_weight():
    texts = [_text(12, 1), _text(2, 2, scale=8.0), _text(5, 3)]
    losses = []
    for logits, ids in texts:
        p = np.exp(logits) / np.exp(logits).sum(axis=1, keepdims=True)
        losses += [-np.log(p[t, ids[t + 1]]) for t in range(len(ids) - 1)]
    assert len(losses) == 16 and np.isclose(
        corpus_perplexity(texts), np.exp(np.mean(losses))
    )


def test_how_a_collection_is_cut_does_not_matter():
    # Texts of equal lengths, one by one or as a batch.
    texts = [_text(6, seed) for seed in range(4)]
    batch = np.stack([t[0] for t in texts]), np.stack([t[1] for t in texts])
    assert np.isclose(corpus_perplexity(texts), perplexity_from_logits(*batch))
