import math

from _load import load_solution

turning_point = load_solution(__file__).turning_point


def agent(bad, answers=None):
    """An agent that is lost after step `bad`,
    and a list of the places it was asked for."""
    asked = []

    def retry(k):
        asked.append(k)
        if k >= bad:
            return False
        return True if answers is None else answers[asked.count(k) - 1]

    return retry, asked


def test_every_place_is_found():
    for n in (2, 3, 7, 16, 33):
        for bad in range(1, n + 1):
            retry, _ = agent(bad)
            assert turning_point(n, retry, 1) == bad, (n, bad)


def test_few_places_are_looked_at():
    for n in (2, 3, 8, 9, 200, 1000):
        for bad in (1, n // 3 + 1, n):
            retry, asked = agent(bad)
            turning_point(n, retry, 1)
            assert len(asked) <= math.ceil(math.log2(n)), (n, bad, asked)


def test_the_two_ends_are_known():
    for bad in (1, 9):
        retry, asked = agent(bad)
        turning_point(9, retry, 3)
        assert 0 not in asked and 9 not in asked


def test_a_run_of_one_step_needs_no_try():
    retry, asked = agent(1)
    assert turning_point(1, retry, 5) == 1 and asked == []


def test_one_success_of_many_is_enough():
    retry, _ = agent(30, [False, False, False, True])
    assert turning_point(50, retry, 4) == 30


def test_too_few_tries_look_like_a_lost_place():
    # With three tries, no place seems to be saved.
    retry, _ = agent(30, [False, False, False, True])
    assert turning_point(50, retry, 3) == 1


def test_it_stops_at_the_first_success():
    retry, asked = agent(6, [False, True])
    assert turning_point(8, retry, 5) == 6
    # Place 4 was saved at the second try, 6 is lost after five, and 5 is saved again.
    assert asked == [4] * 2 + [6] * 5 + [5] * 2


def test_no_place_is_looked_at_again():
    retry, asked = agent(400)
    turning_point(1000, retry, 1)
    assert len(asked) == len(set(asked))
