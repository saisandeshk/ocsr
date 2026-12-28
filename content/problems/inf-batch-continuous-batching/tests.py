import random

from _load import load_solution

finish_steps = load_solution(__file__).finish_steps


def by_seats(requests, slots, refill):
    """The same with a row of seats, each with its own clock."""
    if refill:
        free, out = [0] * slots, []
        for arrival, tokens in requests:
            seat = min(range(slots), key=lambda s: free[s])
            free[seat] = max(free[seat], arrival) + tokens
            out.append(free[seat])
        return out
    out, start = [], 0
    while len(out) < len(requests):
        start = max(start, requests[len(out)][0])
        group = [r for r in requests[len(out) :] if r[0] <= start][:slots]
        out += [start + tokens for _, tokens in group]
        start += max(tokens for _, tokens in group)
    return out


def test_enough_seats_for_all():
    requests = [(0, 3), (0, 1), (0, 7)]
    assert (
        finish_steps(requests, 3, True) == finish_steps(requests, 5, False) == [3, 1, 7]
    )


def test_a_single_seat_serves_one_after_the_other():
    requests = [(0, 3), (0, 1), (0, 7)]
    assert (
        finish_steps(requests, 1, True)
        == finish_steps(requests, 1, False)
        == [3, 4, 11]
    )


def test_a_batch_that_stays_together_waits_for_the_longest():
    assert finish_steps([(0, 10), (0, 1), (0, 1), (0, 1)], 2, False) == [10, 1, 11, 11]


def test_a_free_seat_is_given_away_at_once():
    assert finish_steps([(0, 10), (0, 1), (0, 1), (0, 1)], 2, True) == [10, 1, 2, 3]


def test_who_comes_later_can_join_a_running_batch():
    requests = [(0, 5), (2, 2)]
    assert finish_steps(requests, 2, True) == [5, 4]
    assert finish_steps(requests, 2, False) == [5, 7]


def test_nobody_is_there_for_a_while():
    requests = [(4, 2), (10**9, 3), (10**9 + 1, 1)]
    assert finish_steps(requests, 2, True) == [6, 10**9 + 3, 10**9 + 2]
    assert finish_steps(requests, 2, False) == [6, 10**9 + 3, 10**9 + 4]


def test_without_requests_nothing_is_done():
    assert finish_steps([], 3, True) == [] and finish_steps([], 3, False) == []


def test_random_loads_against_seats_with_clocks():
    rng = random.Random(0)
    for _ in range(300):
        requests = sorted(
            (rng.randint(0, 20), rng.randint(1, 9)) for _ in range(rng.randint(1, 12))
        )
        slots = rng.randint(1, 4)
        for refill in (True, False):
            assert finish_steps(requests, slots, refill) == by_seats(
                requests, slots, refill
            ), (requests, slots)


def test_filling_seats_at_once_ends_much_earlier():
    rng = random.Random(1)
    requests = [
        (0, 800 if rng.random() < 0.05 else rng.randint(1, 100)) for _ in range(400)
    ]
    assert max(finish_steps(requests, 32, True)) < 0.4 * max(
        finish_steps(requests, 32, False)
    )


def test_the_list_of_requests_is_left_as_it_was():
    requests = [(0, 2), (1, 3)]
    finish_steps(requests, 1, True)
    assert requests == [(0, 2), (1, 3)]
