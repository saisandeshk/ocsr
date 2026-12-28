import numpy as np

from _load import load_solution

_module = load_solution(__file__)
build_preference_pair, collate_pairs = (
    _module.build_preference_pair,
    _module.collate_pairs,
)
answer_logprobs = _module.answer_logprobs

PAIRS = [([1, 2, 3], [4, 5], [6]), ([3, 3], [1, 2, 0, 4], [5, 0])]


def test_a_pair_begins_twice_with_the_question():
    pair = build_preference_pair([10, 11], [1, 2, 3], [9])
    assert pair["prompt_len"] == 2
    assert pair["chosen"].tolist() == [10, 11, 1, 2, 3]
    assert pair["rejected"].tolist() == [10, 11, 9]


def test_chosen_rows_first_and_then_the_rejected_ones():
    ids, mask = collate_pairs([build_preference_pair(*p) for p in PAIRS], pad_id=0)
    assert ids.tolist() == [
        [1, 2, 3, 4, 5, 0],
        [3, 3, 1, 2, 0, 4],
        [1, 2, 3, 6, 0, 0],
        [3, 3, 5, 0, 0, 0],
    ]
    want = [
        [0, 0, 0, 1, 1, 0],
        [0, 0, 1, 1, 1, 1],
        [0, 0, 0, 1, 0, 0],
        [0, 0, 1, 1, 0, 0],
    ]
    assert mask.dtype == bool and np.issubdtype(ids.dtype, np.integer)
    assert np.array_equal(mask, want)


def test_the_longest_may_be_a_rejected_one():
    ids, mask = collate_pairs([build_preference_pair([1], [2], [3, 4, 5])], pad_id=-1)
    assert ids.tolist() == [[1, 2, -1, -1], [1, 3, 4, 5]]
    assert mask.astype(int).tolist() == [[0, 1, 0, 0], [0, 1, 1, 1]]


def test_the_probability_of_an_answer_is_a_product():
    # Word 1 has the probability 3/4 and word 0 has 1/4, everywhere.
    logits = np.broadcast_to(np.log([1.0, 3.0]), (2, 4, 2))
    ids = np.array([[0, 1, 1, 0], [0, 1, 0, 0]])
    chosen, rejected = answer_logprobs(
        logits, ids, np.array([[0, 1, 1, 1], [0, 1, 0, 0]]) == 1
    )
    assert np.allclose(np.exp(chosen), [9 / 64])
    assert np.allclose(np.exp(rejected), [3 / 4])


def test_word_by_word_gives_the_same():
    rng = np.random.default_rng(0)
    pairs = [build_preference_pair(*p) for p in PAIRS]
    ids, mask = collate_pairs(pairs, pad_id=0)
    logits = rng.normal(size=(*ids.shape, 7))
    got = answer_logprobs(logits, ids, mask)
    for k, kind in enumerate(("chosen", "rejected")):
        for n, pair in enumerate(pairs):
            total = 0
            for t in range(pair["prompt_len"], len(pair[kind])):
                e = np.exp(logits[2 * k + n, t - 1])
                total += np.log(e[pair[kind][t]] / e.sum())
            assert np.isclose(got[k][n], total)


def test_questions_and_fillers_do_not_count():
    ids, mask = collate_pairs([build_preference_pair([1, 2, 3], [4, 5], [6])], pad_id=0)
    logits = np.random.default_rng(1).normal(size=(2, 5, 7))
    before = np.concatenate(answer_logprobs(logits, ids, mask))
    logits[:, :2] += np.random.default_rng(2).normal(size=(2, 2, 7))
    logits[1, 3:] += np.random.default_rng(3).normal(size=(2, 7))
    assert np.allclose(np.concatenate(answer_logprobs(logits, ids, mask)), before)


def test_large_scores_do_not_overflow():
    logits = np.zeros((2, 3, 2))
    logits[..., 0] = 3000
    with np.errstate(over="raise", invalid="raise", divide="raise"):
        chosen, rejected = answer_logprobs(
            logits, np.array([[0, 0, 0], [0, 0, 1]]), np.array([[0, 1, 1]] * 2) == 1
        )
    assert np.allclose(chosen, [0]) and np.allclose(rejected, [-3000])


def test_what_is_passed_in_stays():
    prompt, chosen, rejected = [1, 2], [3], [4, 5]
    pair = build_preference_pair(prompt, chosen, rejected)
    ids, mask = collate_pairs([pair], pad_id=0)
    before = ids.copy(), mask.copy()
    answer_logprobs(np.zeros((2, 4, 6)), ids, mask)
    assert (prompt, chosen, rejected) == ([1, 2], [3], [4, 5])
    assert pair["chosen"].tolist() == [1, 2, 3]
    assert np.array_equal(ids, before[0]) and np.array_equal(mask, before[1])
