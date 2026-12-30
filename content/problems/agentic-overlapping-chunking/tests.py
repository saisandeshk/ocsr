import pytest

from _load import load_solution

_module = load_solution(__file__)
chunk_tokens, join_hits = _module.chunk_tokens, _module.join_hits


def test_chunks_that_share_one_token():
    assert chunk_tokens(list(range(10)), 4, 1) == [
        [0, 1, 2, 3],
        [3, 4, 5, 6],
        [6, 7, 8, 9],
    ]


def test_a_last_chunk_that_is_shorter():
    assert chunk_tokens(list(range(9)), 5, 2) == [
        [0, 1, 2, 3, 4],
        [3, 4, 5, 6, 7],
        [6, 7, 8],
    ]


def test_without_an_overlap_it_is_a_plain_cut():
    assert chunk_tokens(list("abcdefg"), 3, 0) == [
        ["a", "b", "c"],
        ["d", "e", "f"],
        ["g"],
    ]
    assert chunk_tokens(list("abcdef"), 3, 0) == [["a", "b", "c"], ["d", "e", "f"]]


def test_no_chunk_repeats_only_what_is_known():
    # The second chunk ends with token 7. A chunk from 6 on would hold 6 and 7 alone.
    assert chunk_tokens(list(range(8)), 5, 2) == [[0, 1, 2, 3, 4], [3, 4, 5, 6, 7]]


def test_a_text_that_is_shorter_than_a_chunk():
    assert chunk_tokens([1, 2], 5, 2) == [[1, 2]]
    assert chunk_tokens([1], 5, 4) == [[1]]
    assert chunk_tokens([], 5, 2) == []


def test_all_lengths_keep_the_promise():
    for n in range(1, 30):
        chunks = chunk_tokens(list(range(n)), 6, 4)
        assert all(len(c) == 6 for c in chunks[:-1])
        assert all(a[-4:] == b[:4] for a, b in zip(chunks, chunks[1:]))
        # Each chunk brings something new, and together they hold everything.
        assert chunks[0][0] == 0 and chunks[-1][-1] == n - 1
        assert all(b[-1] > a[-1] for a, b in zip(chunks, chunks[1:]))


def test_an_overlap_that_is_too_large():
    for overlap in (3, 4):
        with pytest.raises(ValueError):
            chunk_tokens([1, 2, 3, 4], 3, overlap)


def test_neighbors_are_joined():
    assert join_hits(list(range(20)), [2, 1], 5, 2) == [list(range(3, 11))]


def test_chunks_that_are_far_apart_stay_apart():
    assert join_hits(list(range(20)), [4, 0], 5, 2) == [
        [0, 1, 2, 3, 4],
        [12, 13, 14, 15, 16],
    ]


def test_neighbors_behind_a_gap_are_joined_too():
    # The chunks 5 and 6 start at 15 and 18.
    assert join_hits(list(range(40)), [6, 0, 5], 5, 2) == [
        [0, 1, 2, 3, 4],
        list(range(15, 23)),
    ]


def test_chunks_that_touch_are_joined():
    assert join_hits(list(range(12)), [0, 1, 3], 3, 0) == [
        [0, 1, 2, 3, 4, 5],
        [9, 10, 11],
    ]


def test_a_large_overlap_reaches_over_a_missing_chunk():
    # Chunks 0 and 2 start at 0 and 4 and are 6 long: they overlap without chunk 1.
    assert join_hits(list(range(20)), [2, 0], 6, 4) == [list(range(10))]


def test_repeated_hits_count_once():
    assert join_hits(list(range(20)), [1, 1, 0, 1], 5, 2) == [list(range(8))]
    assert join_hits(list(range(20)), [], 5, 2) == []


def test_words_that_repeat_do_not_confuse_the_joining():
    assert join_hits(["a"] * 11, [0, 1, 2], 5, 2) == [["a"] * 11]


def test_all_chunks_joined_give_the_text():
    for n in range(1, 30):
        text = list(range(n))
        chunks = chunk_tokens(text, 5, 2)
        assert join_hits(text, list(range(len(chunks))), 5, 2) == [text]


def test_the_arguments_stay_as_they_were():
    text, hits = [1, 2, 3, 4, 5, 6], [1, 0]
    chunks = chunk_tokens(text, 3, 1)
    chunks[0][0] = 99
    join_hits(text, hits, 3, 1)[0][0] = 99
    assert text == [1, 2, 3, 4, 5, 6] and hits == [1, 0]
