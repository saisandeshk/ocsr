import tracemalloc

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
output_projection, last_token_logits = (
    _module.output_projection,
    _module.last_token_logits,
)


def test_one_vector_by_hand():
    # The rows of the table are compared with [2, 3].
    got = output_projection(
        np.array([2.0, 3.0]), np.array([[1.0, 0], [0, 1], [1, 1], [-1, 2]])
    )
    assert np.array_equal(got, [2, 3, 5, 4])


def test_all_positions_of_all_texts():
    rng = np.random.default_rng(0)
    hidden, W = rng.normal(size=(2, 3, 4)), rng.normal(size=(5, 4))
    got = output_projection(hidden, W)
    want = [
        [[sum(h[k] * w[k] for k in range(4)) for w in W] for h in text]
        for text in hidden
    ]
    assert got.shape == (2, 3, 5) and np.allclose(got, want)


def test_a_square_table_is_turned_too():
    W = np.array([[0.0, 1.0], [0.0, 0.0]])
    assert np.array_equal(output_projection(np.array([[3.0, 7.0]]), W), [[7, 0]])


def test_each_text_is_asked_at_its_own_last_word():
    rng = np.random.default_rng(1)
    hidden, W, lengths = (
        rng.normal(size=(4, 6, 3)),
        rng.normal(size=(7, 3)),
        np.array([6, 1, 3, 5]),
    )
    got = last_token_logits(hidden, lengths, W)
    assert got.shape == (4, 7)
    for b, n in enumerate(lengths):
        assert np.allclose(got[b], W @ hidden[b, n - 1])


def test_filler_behind_a_text_does_not_count():
    rng = np.random.default_rng(2)
    hidden, W, lengths = (
        rng.normal(size=(2, 5, 3)),
        rng.normal(size=(4, 3)),
        np.array([2, 4]),
    )
    before = last_token_logits(hidden, lengths, W)
    hidden[0, 2:], hidden[1, 4:] = 1e6, -1e6
    assert np.array_equal(last_token_logits(hidden, lengths, W), before)


def test_a_single_text_keeps_its_axis():
    hidden = np.arange(6.0).reshape(1, 3, 2)
    assert np.array_equal(
        last_token_logits(hidden, np.array([3]), np.array([[1.0, 0], [0, 1], [1, 1]])),
        [[4, 5, 9]],
    )


def test_the_other_positions_are_not_computed():
    # All scores would take 2 * 300 * 20000 * 8 bytes, 96 MB. Two rows take 0.32 MB.
    rng = np.random.default_rng(3)
    hidden, W = rng.normal(size=(2, 300, 8)), rng.normal(size=(20000, 8))
    tracemalloc.start()
    last_token_logits(hidden, np.array([300, 120]), W)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    assert peak < 5e6
