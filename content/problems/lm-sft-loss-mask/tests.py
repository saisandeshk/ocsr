import numpy as np

from _load import load_solution

_module = load_solution(__file__)
response_mask, sft_loss = _module.response_mask, _module.sft_loss


def _random(B=3, T=6, V=5, seed=0):
    rng = np.random.default_rng(seed)
    return rng.normal(size=(B, T, V)), rng.integers(0, V, size=(B, T))


def _word_by_word(logits, ids, prompt_lens, seq_lens):
    """The definition: walk through every answer word."""
    losses = []
    for row, (start, end) in enumerate(zip(prompt_lens, seq_lens)):
        for t in range(max(start, 1), end):
            e = np.exp(logits[row, t - 1])
            losses.append(-np.log(e[ids[row, t]] / e.sum()))
    return np.mean(losses)


def test_the_mask_of_the_drawing():
    want = [[0, 0, 0, 1, 1, 1, 0], [0, 1, 1, 0, 0, 0, 0]]
    got = response_mask(np.array([3, 1]), np.array([6, 3]), 7)
    assert got.dtype == bool
    assert np.array_equal(got, want)


def test_one_answer_word_by_hand():
    # The scores before it are log 1, log 2, log 5, so word 2 has the probability 5/8.
    logits = np.zeros((1, 3, 3))
    logits[0, 1] = np.log([1, 2, 5])
    got = sft_loss(logits, np.array([[0, 1, 2]]), np.array([2]), np.array([3]))
    assert isinstance(got, float)
    assert np.isclose(got, np.log(8 / 5))


def test_word_by_word_gives_the_same():
    logits, ids = _random()
    prompt_lens, seq_lens = np.array([1, 3, 2]), np.array([6, 5, 3])
    want = _word_by_word(logits, ids, prompt_lens, seq_lens)
    assert np.isclose(sft_loss(logits, ids, prompt_lens, seq_lens), want)


def test_a_long_answer_weighs_more():
    # Row 0 has 4 answer words that cost log 2, row 1 has one that costs nothing.
    logits, ids = np.zeros((2, 5, 2)), np.zeros((2, 5), dtype=int)
    logits[1, :, 0] = 100
    assert np.isclose(
        sft_loss(logits, ids, np.array([1, 1]), np.array([5, 2])), 4 / 5 * np.log(2)
    )


def test_questions_and_fillers_do_not_count():
    logits, ids = _random(seed=1)
    prompt_lens, seq_lens = np.array([2, 3, 1]), np.array([4, 5, 3])
    before = sft_loss(logits, ids, prompt_lens, seq_lens)
    for row, (start, end) in enumerate(zip(prompt_lens, seq_lens)):
        logits[row, : start - 1] += np.random.default_rng(row).normal(size=5)
        logits[row, end - 1 :] -= np.random.default_rng(row).normal(size=5)
        ids[row, :start], ids[row, end:] = 4 - ids[row, :start], 4 - ids[row, end:]
    assert np.isclose(sft_loss(logits, ids, prompt_lens, seq_lens), before)


def test_large_scores_do_not_overflow():
    logits = np.zeros((1, 3, 2))
    logits[0, 0], logits[0, 1] = [2000, -2000], [2000, -2000]
    with np.errstate(over="raise", invalid="raise", divide="raise"):
        assert np.isclose(
            sft_loss(logits, np.array([[0, 0, 1]]), np.array([1]), np.array([3])), 2000
        )


def test_the_arrays_stay_as_they_were():
    arrays = [*_random(seed=2), np.array([1, 2, 1]), np.array([4, 6, 3])]
    before = [a.copy() for a in arrays]
    sft_loss(*arrays)
    assert all(np.array_equal(a, b) for a, b in zip(arrays, before))
