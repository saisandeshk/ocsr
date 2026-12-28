import random
import time

from _load import load_solution

Limiter = load_solution(__file__).Limiter


class Clock:
    now = 0

    def __call__(self):
        return self.now


def asked(limit, seconds, times):
    """What one user gets who asks at these times."""
    clock = Clock()
    limiter = Limiter(limit, seconds, clock)
    answers = []
    for clock.now in times:
        answers.append(limiter.allow("ana"))
    return answers


def test_the_limit_is_reached_and_not_passed():
    assert asked(3, 60, [5, 5, 6, 7, 8]) == [True, True, True, False, False]
    assert asked(1, 60, [5, 5]) == [True, False]


def test_a_new_minute_on_the_clock_changes_nothing():
    assert asked(2, 60, [58, 59, 61, 62, 100]) == [True, True, False, False, False]


def test_a_place_is_free_exactly_when_the_time_is_over():
    assert asked(2, 10, [3, 5, 12.5, 13, 14, 15, 16]) == [
        True,
        True,
        False,
        True,
        False,
        True,
        False,
    ]


def test_refused_requests_do_not_count():
    times = [0] + [t / 2 for t in range(1, 20)] + [10]
    assert asked(1, 10, times) == [True] + [False] * 19 + [True]


def test_each_user_has_their_own_limit():
    clock = Clock()
    limiter, other = Limiter(1, 10, clock), Limiter(1, 10, clock)
    assert [
        limiter.allow(user) for user in ["ana", "ben", "ana", ("ben", 2), "ben"]
    ] == [True, True, False, True, False]
    assert other.allow("ana"), "two limiters know nothing of each other"


def test_no_stretch_of_time_has_more_than_the_limit():
    rng = random.Random(5)
    for _ in range(30):
        limit, seconds = rng.randrange(1, 6), rng.randrange(2, 12)
        times = sorted(rng.randrange(80) for _ in range(120))
        allowed = []
        for t, answer in zip(times, asked(limit, seconds, times)):
            recent = [a for a in allowed if t - a < seconds]
            assert answer == (len(recent) < limit), (
                f"limit {limit} in {seconds} s, allowed so far {allowed}, asked at {t}"
            )
            if answer:
                allowed.append(t)


def test_a_large_limit_does_not_make_it_slow():
    clock = Clock()
    limiter = Limiter(8000, 100_000, clock)
    began = time.thread_time()
    answers = []
    for clock.now in range(
        16_000
    ):  # the second half is refused, with 8000 times to remember
        answers.append(limiter.allow("ana"))
    assert answers == [True] * 8000 + [False] * 8000
    assert time.thread_time() - began < 0.5, (
        "does every call go through all remembered requests?"
    )
