import tracemalloc

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
attention_sink_mask, cache_positions = (
    _module.attention_sink_mask,
    _module.cache_positions,
)
window_mask = load_solution(
    "txf-modern-sliding-window-attention"
).build_sliding_window_mask


def test_a_window_of_two_with_one_sink():
    no = -np.inf
    want = [
        [0, no, no, no, no],
        [0, 0, no, no, no],
        [0, 0, 0, no, no],
        [0, no, 0, 0, no],
        [0, no, no, 0, 0],
    ]
    assert np.array_equal(attention_sink_mask(5, 2, 1), want)


def test_without_sinks_the_window_is_left():
    assert np.array_equal(attention_sink_mask(10, 3, 0), window_mask(10, 3))


def test_a_sink_in_the_future_stays_hidden():
    mask = attention_sink_mask(8, 2, 5)
    assert np.all(mask[np.triu_indices(8, k=1)] == -np.inf)


def test_more_sinks_than_words_give_a_causal_mask():
    causal = np.where(np.arange(4) <= np.arange(4)[:, None], 0, -np.inf)
    assert np.array_equal(attention_sink_mask(4, 1, 10), causal)


def test_the_store_of_a_late_word():
    assert cache_positions(9, 3, 2).tolist() == [0, 1, 7, 8, 9]


def test_the_store_at_the_start_of_a_text():
    # Four sinks and a window of 3. They overlap, then they touch, and then a gap opens.
    assert cache_positions(0, 3, 4).tolist() == [0]
    assert cache_positions(2, 3, 4).tolist() == [0, 1, 2]
    assert cache_positions(5, 3, 4).tolist() == [0, 1, 2, 3, 4, 5]
    assert cache_positions(6, 3, 4).tolist() == [0, 1, 2, 3, 4, 5, 6]
    assert cache_positions(7, 3, 4).tolist() == [0, 1, 2, 3, 5, 6, 7]


def test_store_and_mask_say_the_same():
    for window_size, num_sinks in ((1, 0), (3, 0), (3, 2), (2, 5), (30, 1)):
        mask = attention_sink_mask(12, window_size, num_sinks)
        for t in range(12):
            assert np.array_equal(
                cache_positions(t, window_size, num_sinks), np.flatnonzero(mask[t] == 0)
            )


def test_the_store_does_not_grow_with_the_text():
    tracemalloc.start()
    got = cache_positions(10**9, 1000, 4)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    assert len(got) == 1004
    assert got[4] == 10**9 - 999 and got[-1] == 10**9
    assert np.issubdtype(got.dtype, np.integer)
    assert peak < 1_000_000
