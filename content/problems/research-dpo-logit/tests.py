import random

import pytest
from solution import balanced, longer_wins


def make(*lengths):
    return [{"chosen": ["x"] * c, "rejected": ["y"] * r} for c, r in lengths]


def lengths(pairs):
    return [(len(p["chosen"]), len(p["rejected"])) for p in pairs]


def test_the_share_leaves_equal_lengths_out():
    assert longer_wins(make((3, 1), (1, 3), (5, 2), (4, 4), (9, 8))) == pytest.approx(
        3 / 4
    )


def test_without_different_lengths_there_is_no_share():
    assert longer_wins(make((2, 2), (5, 5))) is None
    assert longer_wins([]) is None


def test_the_first_ones_of_the_frequent_kind_stay():
    pairs = make((5, 4), (6, 4), (7, 4), (4, 5), (4, 6))
    assert lengths(balanced(pairs, 10)) == [(5, 4), (6, 4), (4, 5), (4, 6)]


def test_groups_are_as_wide_as_asked_for():
    # Differences of 3 and -3 are in group 0, 4 and -7 are not in the same one
    pairs = make((4, 1), (1, 4), (5, 1), (1, 8))
    assert lengths(balanced(pairs, 3)) == [(4, 1), (1, 4)]
    assert lengths(balanced(pairs, 7)) == lengths(pairs)


def test_a_difference_of_exactly_the_width_is_in_the_first_group():
    assert len(balanced(make((6, 1), (1, 2)), 5)) == 2
    assert len(balanced(make((7, 1), (1, 2)), 5)) == 0


def test_pairs_of_equal_length_always_stay_in_their_place():
    pairs = make((2, 2), (9, 1), (3, 3))
    assert lengths(balanced(pairs, 4)) == [(2, 2), (3, 3)]


def test_afterwards_length_says_nothing_at_any_distance():
    rng = random.Random(0)
    pairs = make(*((rng.randint(5, 60), rng.randint(1, 40)) for _ in range(500)))
    kept = balanced(pairs, 8)
    assert longer_wins(pairs) > 0.6 and longer_wins(kept) == 0.5
    for group in range(8):
        near = [
            p
            for p in kept
            if group * 8 < abs(len(p["chosen"]) - len(p["rejected"])) <= (group + 1) * 8
        ]
        assert longer_wins(near) in (0.5, None)


def test_the_kept_pairs_are_the_same_objects():
    pairs = make((3, 1), (1, 3), (8, 1))
    kept = balanced(pairs, 5)
    assert kept[0] is pairs[0] and kept[1] is pairs[1]
    assert len(pairs) == 3
