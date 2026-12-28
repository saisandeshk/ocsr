import numpy as np

from _load import load_solution

_module = load_solution(__file__)
logit_lens, target_rank_by_layer = _module.logit_lens, _module.target_rank_by_layer
settled_at = _module.settled_at


def _tops(*words, V=4):
    """Logits in which the top word of each layer is given."""
    return np.eye(V)[list(words)] + np.random.default_rng(0).uniform(
        0, 0.5, size=(len(words), V)
    )


def test_one_layer_by_hand():
    # The root of the mean square of [1, 7] is 5.
    got = logit_lens(
        np.array([[1.0, 7.0]]),
        np.array([[1.0, 0.0, 1.0], [0.0, 1.0, -1.0]]),
        np.ones(2),
        eps=0.0,
    )
    assert np.allclose(got, [[0.2, 1.4, -1.2]])


def test_the_gain_weighs_the_features():
    got = logit_lens(np.array([[1.0, 1.0]]), np.eye(2), np.array([2.0, 0.5]), eps=0.0)
    assert np.allclose(got, [[2, 0.5]])


def test_all_layers_are_read_the_same_way():
    rng = np.random.default_rng(1)
    resid, W_U, gain = (
        rng.normal(size=(3, 5)),
        rng.normal(size=(5, 7)),
        rng.uniform(0.5, 2, size=5),
    )
    got = logit_lens(resid, W_U, gain)
    assert got.shape == (3, 7)
    for l in range(3):
        rms = np.sqrt(np.mean(resid[l] ** 2) + 1e-6)
        assert np.allclose(got[l], W_U.T @ (gain * resid[l] / rms))


def test_a_stream_that_has_grown_says_the_same():
    rng = np.random.default_rng(2)
    h, W_U = rng.normal(size=6), rng.normal(size=(6, 4))
    got = logit_lens(np.stack([h, 30 * h]), W_U, np.ones(6), eps=0.0)
    assert np.allclose(got[0], got[1])


def test_ranks_by_hand():
    logits = np.array([[0.1, 0.9, 0.5], [0.9, 0.1, 0.5], [-3.0, -1.0, -2.0]])
    assert target_rank_by_layer(logits, 0).tolist() == [2, 0, 2]
    assert target_rank_by_layer(logits, 2).tolist() == [1, 1, 1]


def test_equal_words_share_a_place():
    assert target_rank_by_layer(np.array([[2.0, 2.0, 1.0, 5.0]]), 0).tolist() == [1]
    assert target_rank_by_layer(np.array([[2.0, 2.0, 1.0, 5.0]]), 1).tolist() == [1]


def test_an_answer_that_gets_lost_has_not_settled():
    assert settled_at(_tops(1, 2, 1, 2, 2)) == 3
    assert settled_at(_tops(2, 2, 0, 2)) == 3


def test_an_answer_that_was_there_from_the_start():
    assert settled_at(_tops(3, 3, 3)) == 0
    got = settled_at(_tops(1))
    assert got == 0 and isinstance(got, int)


def test_an_answer_that_only_the_last_layer_finds():
    assert settled_at(_tops(0, 1, 2, 3)) == 3


def test_the_arguments_stay_as_they_were():
    resid, W_U, gain = np.array([[3.0, 4.0]]), np.eye(2), np.array([2.0, 1.0])
    logit_lens(resid, W_U, gain)
    assert (
        resid.tolist() == [[3, 4]]
        and W_U.tolist() == [[1, 0], [0, 1]]
        and gain.tolist() == [2, 1]
    )
