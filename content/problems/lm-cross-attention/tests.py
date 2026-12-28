import numpy as np

from _load import load_solution

cross_attention = load_solution(__file__).cross_attention

MASK = np.array([1, 1, 1, 0, 0])


def _random(seed=0):
    """3 positions of length 4 ask 5 words of length 6.

    Keys have 2 numbers and values 7.
    """
    rng = np.random.default_rng(seed)
    return [
        rng.normal(size=shape) for shape in ((3, 4), (5, 6), (4, 2), (6, 2), (6, 7))
    ]


def test_one_question_and_two_words_by_hand():
    # The query is [2, 0, 0, 0] and d_k is 4, so the scores are log 3 and 0.
    x_dec, enc = np.array([[2.0]]), np.array([[np.log(3), 8.0], [0.0, 4.0]])
    W_q, W_k = np.array([[1.0, 0, 0, 0]]), np.array([[1.0, 0, 0, 0], [0, 0, 0, 0]])
    output, weights = cross_attention(
        x_dec, enc, W_q, W_k, np.array([[0.0], [1.0]]), np.array([1, 1])
    )
    assert np.allclose(weights, [[0.75, 0.25]])
    assert np.allclose(output, [[7]])


def test_there_is_a_result_for_each_written_position():
    output, weights = cross_attention(*_random(), MASK)
    assert output.shape == (3, 7)
    assert weights.shape == (3, 5)
    assert np.allclose(weights.sum(axis=1), 1)


def test_padding_gets_no_weight_at_all():
    _, weights = cross_attention(*_random(), MASK)
    assert np.all(weights[:, 3:] == 0)
    assert np.all(weights[:, :3] > 0)


def test_it_is_as_if_the_padding_were_not_there():
    x_dec, enc, W_q, W_k, W_v = _random(seed=1)
    output, weights = cross_attention(x_dec, enc, W_q, W_k, W_v, MASK)
    short, short_weights = cross_attention(x_dec, enc[:3], W_q, W_k, W_v, np.ones(3))
    assert np.allclose(output, short)
    assert np.allclose(weights[:, :3], short_weights)


def test_the_first_position_may_look_at_the_last_word():
    x_dec, enc, W_q, W_k, W_v = _random(seed=2)
    _, weights = cross_attention(x_dec, enc, W_q, W_k, W_v, np.ones(5))
    assert np.all(weights > 0)


def test_each_position_asks_on_its_own():
    # So a model can write one word at a time and get the same as with all
    # of them at once.
    x_dec, *rest = _random(seed=3)
    output, _ = cross_attention(x_dec, *rest, MASK)
    for t in range(3):
        assert np.allclose(
            cross_attention(x_dec[t : t + 1], *rest, MASK)[0], output[t : t + 1]
        )


def test_a_mask_of_booleans_and_one_of_floats():
    arrays = _random(seed=4)
    want, _ = cross_attention(*arrays, MASK)
    assert np.allclose(cross_attention(*arrays, MASK.astype(bool))[0], want)
    assert np.allclose(cross_attention(*arrays, MASK.astype(float))[0], want)


def test_a_single_real_word_answers_everything():
    x_dec, enc, W_q, W_k, W_v = _random(seed=5)
    output, _ = cross_attention(x_dec, enc, W_q, W_k, W_v, np.array([0, 0, 1, 0, 0]))
    assert np.allclose(output, np.tile(enc[2] @ W_v, (3, 1)))


def test_the_arrays_stay_as_they_were():
    arrays = [*_random(seed=6), MASK.copy()]
    before = [a.copy() for a in arrays]
    cross_attention(*arrays)
    assert all(np.array_equal(a, b) for a, b in zip(arrays, before))
