import random

from _load import load_solution

_module = load_solution(__file__)
vllm_num_blocks = _module.vllm_num_blocks
fit_reserved = _module.fit_reserved
fit_paged = _module.fit_paged


def test_a_block_that_is_begun_counts():
    assert [vllm_num_blocks(n, 16) for n in (0, 1, 15, 16, 17, 32, 33)] == [
        0,
        1,
        1,
        1,
        2,
        2,
        3,
    ]


def test_reserved_room_does_not_depend_on_the_lengths():
    assert fit_reserved([1, 1, 1, 1], 300, 100) == 3
    assert fit_reserved([100, 0, 50, 1], 399, 100) == 3
    assert fit_reserved([1, 1], 99, 100) == 0


def test_there_may_be_more_room_than_conversations():
    assert fit_reserved([5, 5], 1000, 10) == 2 and fit_paged([5, 5], 1000, 4) == 2
    assert fit_reserved([], 1000, 10) == 0 and fit_paged([], 1000, 4) == 0


def test_blocks_are_taken_as_they_are_needed():
    # 10 blocks of 4: 1 + 3 + 2 + 4 are taken, and nothing is left.
    assert fit_paged([4, 9, 8, 13, 1], 40, 4) == 4


def test_the_first_that_does_not_fit_ends_it():
    assert fit_paged([4, 100, 4, 4], 40, 4) == 1


def test_a_conversation_without_tokens_needs_no_block():
    assert fit_paged([4, 0, 0, 4], 4, 4) == 3


def test_a_piece_of_a_block_is_no_block():
    # Room for 15 tokens has only three blocks of 4.
    assert fit_paged([4, 4, 4, 1], 15, 4) == 3


def test_with_blocks_of_one_token_nothing_is_wasted():
    rng = random.Random(0)
    lengths = [rng.randint(1, 50) for _ in range(100)]
    got = fit_paged(lengths, 1000, 1)
    assert sum(lengths[:got]) <= 1000 < sum(lengths[: got + 1])


def test_paging_never_lets_fewer_in():
    # The largest length is a whole number of blocks,
    # so reserved room consists of blocks as well.
    rng = random.Random(1)
    for _ in range(100):
        lengths = [rng.randint(0, 64) for _ in range(30)]
        pool = rng.randint(0, 2000)
        assert fit_paged(lengths, pool, 16) >= fit_reserved(lengths, pool, 64)


def test_the_list_of_lengths_is_left_as_it_was():
    lengths = [3, 9, 2]
    fit_paged(lengths, 16, 4)
    assert lengths == [3, 9, 2]
