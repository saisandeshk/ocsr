import pytest
from solution import best_rank, file_size, trained

SHAPES = {
    "embed": (100, 8),
    "h.0.q": (8, 8),
    "h.0.up": (32, 8),
    "h.1.q": (8, 8),
    "h.1.up": (32, 8),
    "h.1.seq": (6, 8),
}


def test_a_pair_has_rank_times_both_sides():
    assert trained({"a.q": (10, 6)}, ["q"], 3) == 3 * (10 + 6)


def test_every_matrix_with_a_target_name_counts():
    assert trained(SHAPES, ["q"], 2) == 2 * (16 + 16)
    assert trained(SHAPES, ["q", "up"], 1) == 16 + 40 + 16 + 40


def test_the_last_part_of_the_name_has_to_be_equal():
    # "seq" ends in q, but it is another name
    assert trained({"x.seq": (5, 5), "x.q": (2, 2)}, ["q"], 1) == 4


def test_a_name_without_a_point_works_too():
    assert trained(SHAPES, ["embed"], 1) == 108


def test_a_target_that_fits_nothing_is_an_error():
    for call in (
        lambda: trained(SHAPES, ["query"], 4),
        lambda: best_rank(SHAPES, ["h"], 100),
        lambda: file_size(SHAPES, [], 1),
    ):
        with pytest.raises(ValueError):
            call()


def test_the_best_rank_uses_the_budget():
    # One rank costs 32 numbers
    assert [best_rank(SHAPES, ["q"], b) for b in (31, 32, 95, 96)] == [0, 1, 2, 3]


def test_the_rank_is_limited_by_the_smallest_side():
    assert best_rank(SHAPES, ["q"], 10**9) == 8
    assert best_rank(SHAPES, ["up", "seq"], 10**9) == 6


def test_the_file_holds_every_number():
    assert file_size(SHAPES, ["q"], 4) == 4 * 32 * 2
    assert file_size(SHAPES, ["q"], 4, itemsize=4) == 4 * 32 * 4
