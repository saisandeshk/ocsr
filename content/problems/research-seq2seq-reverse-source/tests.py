import numpy as np

from _load import load_solution

_module = load_solution(__file__)
encoder_batch, distances = _module.encoder_batch, _module.distances


def test_one_sentence_is_turned_around():
    assert encoder_batch([[4, 5, 6]]).tolist() == [[6, 5, 4]]


def test_the_first_word_stands_in_the_last_column():
    got = encoder_batch([[1, 2, 3, 4], [5], [6, 7]], pad=9)
    assert got.tolist() == [[4, 3, 2, 1], [9, 9, 9, 5], [9, 9, 7, 6]]
    assert np.issubdtype(got.dtype, np.integer)


def test_empty_sentences_are_all_filler():
    assert encoder_batch([[], [1, 2]], pad=-1).tolist() == [[-1, -1], [2, 1]]
    assert encoder_batch([[], []]).shape == (2, 0) and encoder_batch([]).shape == (0, 0)


def test_words_that_look_like_filler_are_kept():
    assert encoder_batch([[0, 1, 0], [2]], pad=0).tolist() == [[0, 1, 0], [0, 0, 2]]


def test_the_distances_of_the_same_order():
    assert distances(np.arange(4), 4, False).tolist() == [4, 4, 4, 4]
    assert distances(np.arange(4), 4, True).tolist() == [1, 3, 5, 7]


def test_any_order_agrees_with_two_clocks():
    rng = np.random.default_rng(0)
    for S, T in ((5, 5), (3, 8), (9, 2)):
        align = rng.integers(S, size=T)
        for turned in (False, True):
            order = list(range(S))[::-1] if turned else list(range(S))
            want = [S + j - order.index(p) for j, p in enumerate(align)]
            assert distances(align, S, turned).tolist() == want
            assert distances(align.tolist(), S, turned).tolist() == want


def test_the_mean_stays_and_the_shortest_becomes_one():
    for S in (2, 7, 30):
        plain, turned = (
            distances(np.arange(S), S, False),
            distances(np.arange(S), S, True),
        )
        assert (
            plain.mean() == turned.mean() == S
            and turned.min() == 1
            and turned.max() == 2 * S - 1
        )


def test_the_sentences_stay_as_they_are():
    sentences = [[1, 2, 3], [4]]
    encoder_batch(sentences)
    assert sentences == [[1, 2, 3], [4]]
