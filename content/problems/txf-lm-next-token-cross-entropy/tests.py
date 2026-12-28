import numpy as np

from _load import load_solution

_module = load_solution(__file__)
token_losses, next_token_cross_entropy_loss = (
    _module.token_losses,
    _module.next_token_cross_entropy_loss,
)


def test_two_words_by_hand():
    # Softmax of [0, log 3] is [1/4, 3/4].
    logits = np.array([[0.0, np.log(3)], [5.0, 5.0]])
    assert np.allclose(token_losses(logits, np.array([0, 1])), [np.log(4 / 3)])
    assert np.allclose(token_losses(logits, np.array([1, 0])), [np.log(4)])


def test_a_batch_against_the_definition():
    rng = np.random.default_rng(0)
    logits, ids = rng.normal(size=(2, 5, 7)) * 2, rng.integers(0, 7, size=(2, 5))
    got = token_losses(logits, ids)
    assert got.shape == (2, 4)
    for b in range(2):
        for t in range(4):
            p = np.exp(logits[b, t]) / np.exp(logits[b, t]).sum()
            assert np.isclose(got[b, t], -np.log(p[ids[b, t + 1]]))


def test_the_mean_is_a_plain_number():
    rng = np.random.default_rng(1)
    logits, ids = rng.normal(size=(3, 4, 6)), rng.integers(0, 6, size=(3, 4))
    got = next_token_cross_entropy_loss(logits, ids)
    assert isinstance(got, float) and np.isclose(
        got, token_losses(logits, ids).sum() / 9
    )


def test_a_model_that_knows_the_next_word():
    ids = np.array([2, 0, 3, 1])
    knows = 50.0 * np.eye(4)[np.roll(ids, -1)]
    repeats = 50.0 * np.eye(4)[ids]
    assert next_token_cross_entropy_loss(knows, ids) < 1e-9
    assert next_token_cross_entropy_loss(repeats, ids) > 49


def test_the_last_scores_and_the_first_word_do_not_count():
    rng = np.random.default_rng(2)
    logits, ids = rng.normal(size=(5, 6)), np.array([1, 2, 3, 4, 5])
    before = token_losses(logits, ids)
    logits[-1], ids[0] = 1000 * rng.normal(size=6), 0
    assert np.array_equal(token_losses(logits, ids), before)


def test_no_opinion_costs_the_logarithm_of_the_vocabulary():
    assert np.isclose(
        next_token_cross_entropy_loss(np.zeros((1, 9, 50257)), np.zeros((1, 9), int)),
        np.log(50257),
    )


def test_huge_scores_stay_finite():
    # The last row that counts is far below the others: two equal words,
    # and one that is out of the question.
    logits = np.array(
        [[4000.0, 0, -4000], [4000, 0, -4000], [-4000, -4000, -9000], [0, 0, 0]]
    )
    with np.errstate(over="raise", invalid="raise", divide="raise"):
        assert np.allclose(
            token_losses(logits, np.array([0, 0, 2, 1])), [0, 8000, np.log(2)]
        )


def test_more_axes_and_unchanged_arguments():
    rng = np.random.default_rng(3)
    logits, ids = rng.normal(size=(2, 3, 4, 5)), rng.integers(0, 5, size=(2, 3, 4))
    copies = logits.copy(), ids.copy()
    got = token_losses(logits, ids)
    assert got.shape == (2, 3, 3) and np.allclose(
        got[1, 2], token_losses(logits[1, 2], ids[1, 2])
    )
    assert np.array_equal(logits, copies[0]) and np.array_equal(ids, copies[1])
