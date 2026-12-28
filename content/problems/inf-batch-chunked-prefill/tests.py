import random

import pytest
from _load import load_solution

stream_times = load_solution(__file__).stream_times


def tokens(n):
    """A second for each token."""
    return n


def one(n):
    """Every step takes a second."""
    return 1


def test_a_prompt_in_one_go_and_then_token_by_token():
    assert stream_times([(0, 5, 3)], 100, tokens) == [[5, 6, 7]]


def test_a_prompt_in_pieces():
    # Steps with 4, 4 and 2 tokens of the prompt, then one with the second token.
    assert stream_times([(0, 10, 2)], 4, one) == [[3, 4]]
    assert stream_times([(0, 10, 2)], 4, tokens) == [[10, 11]]


def test_writers_come_first_and_prompts_get_the_rest():
    # The first one writes from the second step on.
    # The other prompt then gets 3 of 4 tokens.
    assert stream_times([(0, 4, 3), (0, 6, 1)], 4, one) == [[1, 2, 3], [3]]


def test_two_prompts_share_a_step():
    # Steps with 3 + 2, then 1 writer + 4, then 1 writer + 1.
    assert stream_times([(0, 3, 3), (0, 7, 1)], 5, tokens) == [[5, 10, 12], [12]]


def test_a_large_budget_lets_a_prompt_stop_everybody():
    got = stream_times([(0, 1, 4), (1.5, 100, 1)], 1000, tokens)
    assert got == [[1, 2, 103, 104], [103]]


def test_writers_that_take_the_whole_budget():
    # Two writers and a budget of 2: the other prompts wait until one of them is done.
    got = stream_times([(0, 1, 4), (0, 1, 3), (0, 1, 2), (0, 2, 1)], 2, one)
    assert got[0] == [1, 2, 3, 4] and got[1] == [1, 2, 3]
    assert got[2] == [4, 5] and got[3] == [6]


def test_the_server_waits_for_the_next_arrival():
    assert stream_times([(2, 3, 2), (50, 4, 1)], 10, tokens) == [[5, 6], [54]]
    assert stream_times([], 10, tokens) == []


def test_an_answer_of_a_single_token():
    assert stream_times([(0, 3, 1), (0, 3, 1)], 3, one) == [[1], [2]]


def test_no_pause_is_longer_than_a_full_step():
    rng = random.Random(0)
    for _ in range(50):
        requests = sorted(
            (rng.random() * 3, rng.randint(1, 400), rng.randint(1, 30))
            for _ in range(12)
        )
        step = lambda n: 0.01 + n / 1000  # noqa: E731
        for budget in (16, 64):
            got = stream_times(requests, budget, step)
            assert [len(t) for t in got] == [r[2] for r in requests]
            for (arrival, *_), t in zip(requests, got):
                assert t[0] > arrival
                assert all(b - a <= step(budget) + 1e-9 for a, b in zip(t, t[1:]))


def test_the_work_of_all_steps_adds_up():
    # With a second for each token, a server that is never idle ends after all tokens
    # but the first of each answer.
    requests = [(0, 13, 4), (0, 1, 9), (0, 40, 2), (0, 7, 7)]
    for budget in (4, 11, 100):
        got = stream_times(requests, budget, tokens)
        assert max(t[-1] for t in got) == pytest.approx(
            sum(p + a - 1 for _, p, a in requests)
        )


def test_the_list_of_requests_is_left_as_it_was():
    requests = [(0, 3, 2), (1, 2, 2)]
    stream_times(requests, 2, one)
    assert requests == [(0, 3, 2), (1, 2, 2)]
