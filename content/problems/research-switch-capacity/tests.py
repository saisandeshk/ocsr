import itertools

import numpy as np
import pytest
from solution import factor_for, lost_share, seats


def by_trying_all(words, experts, room):
    lost = 0
    for way in itertools.product(range(experts), repeat=words):
        lost += sum(max(0, way.count(e) - room) for e in range(experts))
    return lost / experts**words / words


def test_seats_are_rounded_up():
    assert [seats(64, 8, f) for f in (1.0, 1.25, 1.3)] == [8, 10, 11]
    assert seats(10, 3, 1.0) == 4


def test_a_whole_number_of_seats_stays_as_it_is():
    # In floats, 1.1 * 10 is a little more than 11
    assert seats(10, 1, 1.1) == 11
    assert seats(100, 10, 1.1) == 11
    assert type(seats(100, 10, 1.1)) is int


def test_the_share_agrees_with_all_possible_cases():
    cases = ((4, 2, 1.0), (6, 3, 1.0), (6, 3, 1.5), (5, 2, 1.2), (4, 1, 0.5))
    for words, experts, factor in cases:
        want = by_trying_all(words, experts, seats(words, experts, factor))
        assert lost_share(words, experts, factor) == pytest.approx(want, abs=1e-9)


def test_with_a_seat_for_everybody_nobody_is_lost():
    assert lost_share(100, 4, 4.0) == 0.0
    assert lost_share(50, 1, 1.0) == 0.0


def test_the_share_agrees_with_a_simulation():
    rng = np.random.default_rng(0)
    loads = rng.multinomial(400, np.full(8, 1 / 8), size=20_000)
    want = np.maximum(loads - 55, 0).sum(axis=1).mean() / 400
    assert lost_share(400, 8, 1.1) == pytest.approx(want, abs=3e-4)


def test_a_larger_batch_loses_less():
    shares = [lost_share(n, 8, 1.1) for n in (80, 800, 8000)]
    assert shares[0] > shares[1] > shares[2]
    assert np.isfinite(shares).all()


def test_the_factor_is_the_smallest_that_keeps_the_limit():
    for words, experts, limit in ((64, 8, 0.01), (1000, 16, 0.002), (4096, 8, 1e-5)):
        f = factor_for(words, experts, limit)
        assert lost_share(words, experts, f) <= limit
        assert f == 1.0 or lost_share(words, experts, round(f - 0.01, 2)) > limit


def test_a_generous_limit_needs_no_spare_seats():
    assert factor_for(64, 8, 0.9) == 1.0
