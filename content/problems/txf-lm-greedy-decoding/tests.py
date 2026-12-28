import numpy as np

from _load import load_solution

_module = load_solution(__file__)
greedy_decode = _module.greedy_decode
forward = load_solution("txf-lm-full-forward-pass").full_lm_forward
init_blocks = load_solution("txf-block-stack-blocks").init_blocks


def _model(seed=0, V=9, d=8):
    rng = np.random.default_rng(seed)
    return (
        rng.normal(size=(V, d)),
        init_blocks(rng, 2, d, 16, std=0.3),
        2,
        False,
        rng.normal(size=(V, d)),
    )


def _slowly(ids, model, n):
    """One text and one word at a time, without an end."""
    texts = [list(row) for row in ids]
    for text in texts:
        for _ in range(n):
            T = len(text)
            mask = np.triu(np.full((T, T), -np.inf), k=1)
            scores = forward(np.array([text]), *model, mask=mask)[0, -1]
            text.append(int(np.argmax(scores)))
    return np.array(texts)


def test_a_model_that_counts():
    # Word i is followed by i + 1: the output row of i + 1 is the large row of i.
    # Positions do not matter then.
    E = 100 * np.eye(6)
    got = greedy_decode(np.array([[0, 1]]), E, [], 1, False, np.roll(E, 1, axis=0), 4)
    assert got.tolist() == [[0, 1, 2, 3, 4, 5]] and np.issubdtype(got.dtype, np.integer)


def test_a_batch_is_continued_as_text_by_text():
    for seed in range(4):
        model, ids = _model(seed), np.array([[1, 2, 3], [4, 5, 6], [7, 8, 0]])
        assert np.array_equal(greedy_decode(ids, *model, 6), _slowly(ids, model, 6))


def test_the_mask_is_used():
    # With the future in sight, the scores at the last position would come
    # from other vectors.
    model, ids = _model(5), np.random.default_rng(5).integers(0, 9, size=(8, 5))
    masked = greedy_decode(ids, *model, 1)[:, -1]
    assert np.array_equal(masked, _slowly(ids, model, 1)[:, -1])


def test_a_finished_text_only_gets_the_end():
    E = 100 * np.eye(6)
    model = E, [], 1, False, np.roll(E, 1, axis=0)
    # Everybody counts up to 3, which is the end.
    # Without it, the first would go on with 4.
    got = greedy_decode(np.array([[1], [0]]), *model, 6, end_token=3)
    assert got.tolist() == [[1, 2, 3, 3], [0, 1, 2, 3]]


def test_a_single_text_stops_at_its_end():
    E = 100 * np.eye(6)
    model = E, [], 1, False, np.roll(E, 1, axis=0)
    assert greedy_decode(np.array([[1]]), *model, 50, end_token=2).tolist() == [[1, 2]]


def test_an_end_in_the_question_does_not_count():
    E = 100 * np.eye(6)
    model = E, [], 1, False, np.roll(E, 1, axis=0)
    got = greedy_decode(np.array([[4, 4, 1], [4, 0, 2]]), *model, 9, end_token=4)
    assert got.tolist() == [[4, 4, 1, 2, 3, 4], [4, 0, 2, 3, 4, 4]]


def test_the_word_zero_can_be_the_end():
    E = 100 * np.eye(4)
    model = E, [], 1, False, np.roll(E, 1, axis=0)
    assert greedy_decode(np.array([[1], [2]]), *model, 9, end_token=0).tolist() == [
        [1, 2, 3, 0],
        [2, 3, 0, 0],
    ]


def test_the_limit_holds_without_an_end():
    E = 100 * np.eye(6)
    model = E, [], 1, False, np.roll(E, 1, axis=0)
    assert greedy_decode(np.array([[0]]), *model, 2, end_token=5).tolist() == [
        [0, 1, 2]
    ]
    assert greedy_decode(np.array([[0, 3]]), *model, 0).tolist() == [[0, 3]]


def test_the_given_texts_are_not_changed():
    model, ids = _model(1), np.array([[1, 2], [3, 4]])
    greedy_decode(ids, *model, 3, end_token=7)
    assert ids.tolist() == [[1, 2], [3, 4]]
